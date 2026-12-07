"""Avaliação offline da correção: compara previsões com rótulos de especialistas.

Uso:
  python -m app.grading.evaluation score --dataset D.jsonl --predictions P.jsonl [--out-md R.md --out-json R.json]
  python -m app.grading.evaluation run --dataset D.jsonl --provider modulo:fabrica --out P.jsonl

Nenhum número aqui é acurácia "do produto" sem um conjunto rotulado por especialistas e licenciado.
"""

import argparse
import importlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Any

from pydantic import BaseModel, Field, ValidationError, field_validator

from app.grading.pipeline import GradingFailure, GradingPipeline
from app.grading.provider import ProviderError
from app.grading.rules import COMPETENCY_IDS, get_rules
from app.grading.schemas import EssayInput, GradingResult

MIN_RECOMMENDED_CASES = 100
LEVELS = get_rules().levels


class Label(BaseModel):
    anulada: bool
    motivo: str | None = None
    notas: dict[str, int] | None = None
    tangenciamento: bool | None = None

    @field_validator("notas")
    @classmethod
    def valid_scores(cls, value: dict[str, int] | None) -> dict[str, int] | None:
        if value is None:
            return value
        if set(value) != set(COMPETENCY_IDS) or any(v not in LEVELS for v in value.values()):
            raise ValueError("notas devem ter C1..C5 com níveis 0/40/80/120/160/200")
        return value


class Case(BaseModel):
    id: str
    origem: str = Field(pattern="^(sintetica|licenciada|especialista)$")
    licenca: str = ""
    tema: str
    textos_motivadores: str = ""
    texto: str
    rotulo: Label


class Prediction(BaseModel):
    id: str
    resultado: GradingResult | None = None
    erro: str | None = None
    latencia_ms: int | None = None


def load_cases(path: Path) -> list[Case]:
    cases = [Case.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [case.id for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("ids duplicados no conjunto de referência")
    return cases


def load_predictions(path: Path) -> dict[str, Prediction]:
    items = [Prediction.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return {item.id: item for item in items}


def percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(pct / 100 * len(ordered)) - 1)]


def _rate(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def run_dataset(pipeline: GradingPipeline, cases: list[Case]) -> list[Prediction]:
    predictions = []
    for case in cases:
        try:
            essay = EssayInput(texto=case.texto, tema=case.tema, textos_motivadores=case.textos_motivadores)
            result = pipeline.grade(essay)
            predictions.append(Prediction(id=case.id, resultado=result, latencia_ms=result.uso.latencia_ms))
        except GradingFailure as error:
            predictions.append(Prediction(id=case.id, erro=error.code))
        except ProviderError:
            predictions.append(Prediction(id=case.id, erro="provedor"))
        except ValidationError:
            predictions.append(Prediction(id=case.id, erro="entrada_invalida"))
    return predictions


def compute_metrics(cases: list[Case], predictions: dict[str, Prediction]) -> dict[str, Any]:
    paired = [(case, predictions.get(case.id)) for case in cases]
    answered = [(c, p.resultado) for c, p in paired if p is not None and p.resultado is not None]
    errors = Counter(
        (p.erro if p is not None and p.erro else "sem_previsao")
        for _, p in paired
        if p is None or p.resultado is None
    )

    warnings: list[str] = []
    if len(cases) < MIN_RECOMMENDED_CASES:
        warnings.append(
            f"Amostra insuficiente: {len(cases)} caso(s); o handoff pede pelo menos {MIN_RECOMMENDED_CASES}. "
            "Os números NÃO representam a acurácia do produto."
        )
    origins = Counter(case.origem for case in cases)
    if origins.get("sintetica"):
        warnings.append(
            f"{origins['sintetica']} caso(s) sintético(s): rótulos construídos pela equipe, sem valor como gabarito de nota."
        )
    if not any(case.rotulo.notas for case in cases):
        warnings.append("Nenhum caso com notas por competência rotuladas: MAE e concordância não foram calculados.")

    # Anulação
    annulled_label = [(c, r) for c, r in answered if c.rotulo.anulada]
    not_annulled_label = [(c, r) for c, r in answered if not c.rotulo.anulada]
    false_annulments = [c.id for c, r in not_annulled_label if r.status == "anulada"]
    missed = [c.id for c, r in annulled_label if r.status != "anulada"]
    wrong_reason = [
        c.id for c, r in annulled_label if r.status == "anulada" and c.rotulo.motivo and r.anulacao.criterio != c.rotulo.motivo
    ]

    # Competências
    per_competency: dict[str, Any] = {}
    scored = [(c, r) for c, r in answered if c.rotulo.notas and not c.rotulo.anulada and r.status == "avaliada"]
    for competency_id in COMPETENCY_IDS:
        diffs, exact, near = [], 0, 0
        predicted_levels: Counter[int] = Counter()
        for case, result in scored:
            predicted = next(item.nota for item in result.competencias if item.id == competency_id)
            expected = case.rotulo.notas[competency_id]
            diffs.append(predicted - expected)
            exact += predicted == expected
            near += abs(predicted - expected) <= 40
            predicted_levels[predicted] += 1
        per_competency[competency_id] = {
            "n": len(diffs),
            "mae": round(mean(abs(d) for d in diffs), 2) if diffs else None,
            "vies_medio": round(mean(diffs), 2) if diffs else None,
            "concordancia_exata": _rate(exact, len(diffs)),
            "concordancia_ate_um_nivel": _rate(near, len(diffs)),
            "distribuicao_prevista": {str(level): predicted_levels.get(level, 0) for level in LEVELS},
        }
    total_diffs = [abs(r.nota_geral - sum(c.rotulo.notas.values())) for c, r in scored]

    # Tangenciamento
    tang_labeled = [(c, r) for c, r in answered if c.rotulo.tangenciamento is not None and r.status == "avaliada"]
    def flagged(result: GradingResult) -> bool:
        return any(a.regra == "P_TANGENCIAMENTO" for item in result.competencias for a in item.ajustes)
    false_tang = [c.id for c, r in tang_labeled if not c.rotulo.tangenciamento and flagged(r)]
    tang_negatives = sum(1 for c, _ in tang_labeled if not c.rotulo.tangenciamento)

    # Evidências, JSON, latência, custo
    graded = [r for _, r in answered if r.status == "avaliada"]
    positive = [item for r in graded for item in r.competencias if item.nota > 0]
    covered = sum(1 for item in positive if item.evidencias)
    all_results = [r for _, r in answered]
    calls = sum(r.uso.chamadas for r in all_results)
    invalid_calls = sum(r.uso.json_invalido for r in all_results)
    latencies = [p.latencia_ms for _, p in paired if p is not None and p.latencia_ms is not None]
    costs = [r.uso.custo_estimado_usd for r in all_results if r.uso.custo_estimado_usd is not None]

    return {
        "n_casos": len(cases),
        "origens": dict(origins),
        "n_com_resultado": len(answered),
        "falhas": dict(errors),
        "taxa_falha_correcao": _rate(sum(errors.values()), len(cases)),
        "anulacao": {
            "n_rotulados_anulados": len(annulled_label),
            "n_rotulados_nao_anulados": len(not_annulled_label),
            "falsa_anulacao_taxa": _rate(len(false_annulments), len(not_annulled_label)),
            "falsa_anulacao_ids": false_annulments,
            "anulacao_perdida_taxa": _rate(len(missed), len(annulled_label)),
            "anulacao_perdida_ids": missed,
            "motivo_divergente_ids": wrong_reason,
        },
        "competencias": per_competency,
        "nota_geral": {
            "n": len(total_diffs),
            "mae": round(mean(total_diffs), 2) if total_diffs else None,
        },
        "tangenciamento": {
            "n_rotulados": len(tang_labeled),
            "falso_tangenciamento_taxa": _rate(len(false_tang), tang_negatives),
        },
        "cobertura_evidencias": _rate(covered, len(positive)),
        "json_invalido_taxa_por_chamada": _rate(invalid_calls, calls),
        "revisao_recomendada_taxa": _rate(sum(r.revisao_recomendada for r in all_results), len(all_results)),
        "latencia_ms": {"p50": percentile(latencies, 50), "p95": percentile(latencies, 95), "n": len(latencies)},
        "custo_por_correcao_usd": {
            "media": round(mean(costs), 6) if costs else None,
            "n_com_custo": len(costs),
        },
        "versoes_nos_resultados": sorted({r.versoes.configuracao for r in all_results}),
        "nao_medido": [
            "consistência entre execuções (exige repetir a mesma redação)",
            "taxa de retrabalho humano (exige revisão humana em produção)",
            "concordância com especialistas fora dos casos rotulados",
        ],
        "avisos": warnings,
    }


def _fmt(value: Any) -> str:
    return "n/d" if value is None else str(value)


def render_markdown(metrics: dict[str, Any]) -> str:
    lines = ["# Relatório de avaliação da correção", ""]
    for warning in metrics["avisos"]:
        lines.append(f"> **Aviso:** {warning}")
    lines += [
        "",
        f"Casos: {metrics['n_casos']} (com resultado: {metrics['n_com_resultado']}); falhas: {metrics['falhas'] or 'nenhuma'}.",
        "",
        "## Anulação",
        "",
        f"- Falsa anulação: {_fmt(metrics['anulacao']['falsa_anulacao_taxa'])} "
        f"(entre {metrics['anulacao']['n_rotulados_nao_anulados']} não anulados)",
        f"- Anulação perdida: {_fmt(metrics['anulacao']['anulacao_perdida_taxa'])} "
        f"(entre {metrics['anulacao']['n_rotulados_anulados']} anulados)",
        "",
        "## Por competência",
        "",
        "| Competência | n | MAE | Viés | Exata | ≤ 1 nível |",
        "|---|---|---|---|---|---|",
    ]
    for competency_id, item in metrics["competencias"].items():
        lines.append(
            f"| {competency_id} | {item['n']} | {_fmt(item['mae'])} | {_fmt(item['vies_medio'])} | "
            f"{_fmt(item['concordancia_exata'])} | {_fmt(item['concordancia_ate_um_nivel'])} |"
        )
    lines += [
        "",
        f"MAE da nota geral: {_fmt(metrics['nota_geral']['mae'])} (n={metrics['nota_geral']['n']})",
        f"Falso tangenciamento: {_fmt(metrics['tangenciamento']['falso_tangenciamento_taxa'])}",
        f"Cobertura de evidências (notas > 0 com citação verificada): {_fmt(metrics['cobertura_evidencias'])}",
        f"JSON inválido por chamada: {_fmt(metrics['json_invalido_taxa_por_chamada'])}",
        f"Revisão humana recomendada: {_fmt(metrics['revisao_recomendada_taxa'])}",
        f"Latência p50/p95 (ms): {_fmt(metrics['latencia_ms']['p50'])} / {_fmt(metrics['latencia_ms']['p95'])}",
        f"Custo médio por correção (USD): {_fmt(metrics['custo_por_correcao_usd']['media'])}",
        "",
        "## Não medido",
        "",
        *[f"- {item}" for item in metrics["nao_medido"]],
        "",
    ]
    return "\n".join(lines)


def _load_provider(spec: str):  # noqa: ANN202
    module_name, _, factory = spec.partition(":")
    if not module_name or not factory:
        raise SystemExit("--provider deve ser no formato modulo:fabrica")
    return getattr(importlib.import_module(module_name), factory)()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.grading.evaluation")
    sub = parser.add_subparsers(dest="command", required=True)
    score = sub.add_parser("score", help="calcula métricas de previsões já geradas")
    score.add_argument("--dataset", type=Path, required=True)
    score.add_argument("--predictions", type=Path, required=True)
    score.add_argument("--out-json", type=Path)
    score.add_argument("--out-md", type=Path)
    run = sub.add_parser("run", help="roda o pipeline sobre o conjunto com um provedor")
    run.add_argument("--dataset", type=Path, required=True)
    run.add_argument("--provider", required=True)
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--limit", type=int)
    args = parser.parse_args(argv)

    cases = load_cases(args.dataset)
    if args.command == "run":
        selected = cases[: args.limit] if args.limit else cases
        predictions = run_dataset(GradingPipeline(_load_provider(args.provider)), selected)
        args.out.write_text("".join(p.model_dump_json() + "\n" for p in predictions), encoding="utf-8")
        print(f"{len(predictions)} previsões gravadas em {args.out}", file=sys.stderr)
        return 0

    metrics = compute_metrics(cases, load_predictions(args.predictions))
    if args.out_json:
        args.out_json.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    report = render_markdown(metrics)
    if args.out_md:
        args.out_md.write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
