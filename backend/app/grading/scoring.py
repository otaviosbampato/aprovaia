"""Etapas determinísticas: decisão de anulação, tetos, validação de evidências e soma."""

from dataclasses import dataclass, field

from app.grading.prompts import model_annulment_ids
from app.grading.rules import COMPETENCY_IDS, Rules
from app.grading.schemas import (
    Adjustment,
    Annulment,
    AnnulmentStage,
    CompetencyResult,
    CompetencyStage,
    Evidence,
    Signal,
    VerificationStage,
)
from app.grading.text import normalize, quote_in_text

TANGENTIAL = "tangenciamento"


@dataclass
class Decision:
    annulment: Annulment | None = None
    tangential: bool = False
    alerts: list[str] = field(default_factory=list)
    review: bool = False


def _verified(signal: Signal, essay_norm: str) -> bool:
    return signal.presente and signal.confianca == "alta" and quote_in_text(signal.evidencia, essay_norm)


def decide_signals(rules: Rules, stage: AnnulmentStage, essay: str) -> Decision:
    """Só anula/limita com confiança alta E citação existente no texto; o resto vira alerta."""
    essay_norm = normalize(essay)
    decision = Decision()
    by_id = {signal.criterio: signal for signal in stage.sinais}
    for criterion_id in model_annulment_ids(rules):
        signal = by_id.get(criterion_id)
        if signal is None or not signal.presente:
            continue
        description = rules.annulment_description(criterion_id)
        if decision.annulment is None and _verified(signal, essay_norm):
            decision.annulment = Annulment(
                criterio=criterion_id,
                descricao=description,
                evidencia=signal.evidencia,
                origem="modelo",
            )
        elif decision.annulment is None:
            decision.alerts.append(
                f"Possível causa de anulação não confirmada ({criterion_id}): a redação foi pontuada, "
                "mas vale revisão humana."
            )
            decision.review = True
    if decision.annulment is not None:
        return decision

    tangential = by_id.get(TANGENTIAL)
    if tangential is not None and tangential.presente:
        if _verified(tangential, essay_norm):
            decision.tangential = True
        else:
            decision.alerts.append(
                "Possível tangenciamento ao tema não confirmado: o teto de 40 pontos não foi aplicado."
            )
            decision.review = True
    return decision


@dataclass
class Aggregate:
    competencies: list[CompetencyResult]
    total: int
    alerts: list[str]
    review: bool


def aggregate(
    rules: Rules,
    stages: dict[str, CompetencyStage],
    decision: Decision,
    verification: VerificationStage | None,
    essay: str,
) -> Aggregate:
    essay_norm = normalize(essay)
    capped_ids, cap = rules.tangential_cap
    alerts = list(decision.alerts)
    review = decision.review
    results: list[CompetencyResult] = []

    for competency_id in COMPETENCY_IDS:
        stage = stages[competency_id]
        meta = rules.competency(competency_id)
        evidences: list[Evidence] = [e for e in stage.evidencias if quote_in_text(e.trecho, essay_norm)]
        dropped = len(stage.evidencias) - len(evidences)
        if dropped:
            alerts.append(f"{competency_id}: {dropped} citação(ões) não encontrada(s) no texto foram descartadas.")
        if stage.nivel > 0 and not evidences:
            alerts.append(f"{competency_id}: nota sem citação verificável no texto; revisar.")
            review = True
        if stage.confianca == "baixa":
            alerts.append(f"{competency_id}: avaliação com confiança baixa.")
            review = True

        score = stage.nivel
        adjustments: list[Adjustment] = []
        if decision.tangential and competency_id in capped_ids and score > cap:
            adjustments.append(
                Adjustment(
                    regra="P_TANGENCIAMENTO",
                    de=score,
                    para=cap,
                    motivo=f"Tangenciamento ao tema limita a {cap} pontos (Cartilha 2026, p. 27 e 40 do PDF).",
                )
            )
            score = cap
        if competency_id == "C5" and stage.desrespeita_direitos_humanos:
            if quote_in_text(stage.trecho_direitos_humanos, essay_norm) and stage.confianca != "baixa":
                if score > 0:
                    adjustments.append(
                        Adjustment(
                            regra="P_DIREITOS_HUMANOS",
                            de=score,
                            para=0,
                            motivo="Proposta que desrespeita os direitos humanos recebe 0 na Competência V (Cartilha 2026, p. 39-40 do PDF).",
                        )
                    )
                    score = 0
            else:
                alerts.append("C5: possível desrespeito aos direitos humanos não confirmado; revisar.")
                review = True

        results.append(
            CompetencyResult(
                id=competency_id,
                nome=meta["nome"],
                nota=score,
                justificativa=stage.justificativa,
                evidencias=evidences,
                pontos_fortes=stage.pontos_fortes,
                melhorias=stage.melhorias,
                confianca=stage.confianca,
                ajustes=adjustments,
            )
        )

    if verification is not None:
        for item in verification.inconsistencias:
            alerts.append(f"Verificação cruzada ({item.competencia}): {item.motivo}")
            review = True

    return Aggregate(results, sum(item.nota for item in results), alerts, review)
