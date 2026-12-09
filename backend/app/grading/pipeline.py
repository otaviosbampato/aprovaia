import hashlib
import json
import logging
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.grading import prompts
from app.grading.provider import GradingProvider, ProviderError
from app.grading.rules import COMPETENCY_IDS, Rules, get_rules
from app.grading.schemas import (
    Annulment,
    AnnulmentStage,
    CompetencyStage,
    EssayInput,
    GradingResult,
    Usage,
    VerificationStage,
    Versions,
)
from app.grading.scoring import Decision, aggregate, decide_signals
from app.grading.text import assess_adequacy

logger = logging.getLogger("aprovaia.grading")
T = TypeVar("T", bound=BaseModel)

_MAX_OUTPUT_TOKENS = {"annulment": 1200, "competency": 1800, "verification": 900}
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
_RETRY_NOTE = (
    "\n\nATENÇÃO: sua resposta anterior não era um JSON válido no formato pedido. "
    "Responda de novo, apenas com o objeto JSON exato, usando somente os níveis permitidos."
)


class GradingFailure(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class _Stats:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    tokens_known: bool = True
    invalid_json: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)

    def record(self, input_tokens: int | None, output_tokens: int | None) -> None:
        with self.lock:
            self.calls += 1
            if input_tokens is None or output_tokens is None:
                self.tokens_known = False
            else:
                self.input_tokens += input_tokens
                self.output_tokens += output_tokens

    def invalid(self) -> None:
        with self.lock:
            self.invalid_json += 1


def _parse(text: str, model: type[T]) -> T:
    cleaned = _FENCE.sub("", text.strip())
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("sem objeto JSON")
    return model.model_validate(json.loads(cleaned[start : end + 1]))


def config_fingerprint(rules: Rules, provider: GradingProvider) -> str:
    blob = "|".join([rules.sha256, prompts.prompt_fingerprint(rules), provider.name, provider.model])
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


class GradingPipeline:
    def __init__(
        self,
        provider: GradingProvider,
        rules: Rules | None = None,
        *,
        max_workers: int = 5,
        price_input_per_mtok: float | None = None,
        price_output_per_mtok: float | None = None,
    ) -> None:
        self.provider = provider
        self.rules = rules or get_rules()
        self.max_workers = max_workers
        self.price_input = price_input_per_mtok
        self.price_output = price_output_per_mtok
        self.fingerprint = config_fingerprint(self.rules, provider)

    def _call(self, system: str, user: str, model: type[T], kind: str, stats: _Stats) -> T:
        for attempt in (1, 2):
            reply = self.provider.complete(
                system=system,
                user=user if attempt == 1 else user + _RETRY_NOTE,
                max_output_tokens=_MAX_OUTPUT_TOKENS[kind],
            )
            stats.record(reply.input_tokens, reply.output_tokens)
            try:
                return _parse(reply.text, model)
            except (ValueError, ValidationError):
                stats.invalid()
                logger.warning("grading.invalid_output stage=%s attempt=%d", kind, attempt)
        raise GradingFailure("invalid_output", "O provedor de IA devolveu uma resposta inválida.")

    def _versions(self) -> Versions:
        return Versions(
            regras=self.rules.version,
            cartilha_sha256=self.rules.source_sha256,
            pipeline=prompts.PIPELINE_VERSION,
            configuracao=self.fingerprint,
            provedor=self.provider.name,
            modelo=self.provider.model,
        )

    def _usage(self, stats: _Stats, started: float) -> Usage:
        known = stats.tokens_known and stats.calls > 0
        cost = None
        if known and self.price_input is not None and self.price_output is not None:
            cost = round(
                (stats.input_tokens * self.price_input + stats.output_tokens * self.price_output) / 1_000_000, 6
            )
        return Usage(
            chamadas=stats.calls,
            tokens_entrada=stats.input_tokens if known else None,
            tokens_saida=stats.output_tokens if known else None,
            latencia_ms=int((time.monotonic() - started) * 1000),
            json_invalido=stats.invalid_json,
            custo_estimado_usd=cost,
        )

    def _annulled(self, annulment: Annulment, alerts: list[str], stats: _Stats, started: float) -> GradingResult:
        return GradingResult(
            status="anulada",
            nota_geral=0,
            competencias=[],
            anulacao=annulment,
            alertas=alerts,
            revisao_recomendada=annulment.origem == "modelo",
            versoes=self._versions(),
            uso=self._usage(stats, started),
        )

    def grade(self, essay: EssayInput) -> GradingResult:
        started = time.monotonic()
        stats = _Stats()
        rules = self.rules

        adequacy = assess_adequacy(rules, essay.texto, essay.textos_motivadores)
        if adequacy.anulacao is not None:
            criterion = adequacy.anulacao.criterio
            return self._annulled(
                Annulment(
                    criterio=criterion,
                    descricao=rules.annulment_description(criterion),
                    origem="regra",
                ),
                [
                    "A detecção de texto insuficiente e de língua estrangeira é uma aproximação para texto "
                    "digitado; se discordar, revise o texto enviado."
                ]
                if criterion != "em_branco"
                else [],
                stats,
                started,
            )

        nonce = prompts.new_nonce()
        base = prompts.materials(essay, nonce)
        signals = self._call(prompts.annulment_system(rules), base, AnnulmentStage, "annulment", stats)
        decision: Decision = decide_signals(rules, signals, essay.texto)
        if decision.annulment is not None:
            return self._annulled(decision.annulment, decision.alerts, stats, started)

        copy_note = (
            f"Medição automática: {round(100 * adequacy.proporcao_copiada)}% das palavras da redação "
            "repetem trechos dos textos motivadores."
            if adequacy.proporcao_copiada > 0
            else ""
        )
        c2_user = prompts.materials(essay, nonce, copy_note=copy_note)

        def grade_competency(competency_id: str) -> CompetencyStage:
            user = c2_user if competency_id == "C2" else base
            return self._call(
                prompts.competency_system(rules, competency_id), user, CompetencyStage, "competency", stats
            )

        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(COMPETENCY_IDS))) as pool:
            futures = {cid: pool.submit(grade_competency, cid) for cid in COMPETENCY_IDS}
            stages = {cid: future.result() for cid, future in futures.items()}

        verification: VerificationStage | None = None
        extra_alerts: list[str] = []
        summary = "NOTAS ATRIBUÍDAS:\n" + "\n".join(
            f"{cid}: {stages[cid].nivel} — {stages[cid].justificativa}" for cid in COMPETENCY_IDS
        )
        try:
            verification = self._call(
                prompts.verification_system(rules),
                prompts.verification_user(essay, nonce, summary),
                VerificationStage,
                "verification",
                stats,
            )
        except (GradingFailure, ProviderError):
            extra_alerts.append("A verificação cruzada não pôde ser executada nesta correção.")

        result = aggregate(rules, stages, decision, verification, essay.texto)
        alerts = [*adequacy.alertas, *result.alerts, *extra_alerts]
        return GradingResult(
            status="avaliada",
            nota_geral=result.total,
            competencias=result.competencies,
            alertas=alerts,
            revisao_recomendada=result.review or bool(extra_alerts),
            versoes=self._versions(),
            uso=self._usage(stats, started),
        )
