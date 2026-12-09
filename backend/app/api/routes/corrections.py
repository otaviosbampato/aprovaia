import logging
import time

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from app.api import deps
from app.core.errors import ApiError
from app.core.rate_limit import RateLimits
from app.grading.pipeline import GradingFailure, GradingPipeline
from app.grading.provider import ProviderError, ProviderUnavailable
from app.grading.schemas import EssayInput, GradingResult
from app.models import User

logger = logging.getLogger("aprovaia.corrections")

router = APIRouter(
    prefix="/corrections",
    tags=["corrections"],
    dependencies=[Depends(deps.enforce_trusted_origin)],
)

_UNAVAILABLE = ApiError(
    503,
    "grading_unavailable",
    "A correção por IA está temporariamente indisponível. Tente novamente mais tarde.",
)


class CorrectionStatus(BaseModel):
    disponivel: bool
    versao_regras: str


def _pipeline(request: Request) -> GradingPipeline:
    return request.app.state.grading_pipeline


@router.get("/status", response_model=CorrectionStatus)
def correction_status(
    _user: User = Depends(deps.get_verified_user), pipeline: GradingPipeline = Depends(_pipeline)
) -> CorrectionStatus:
    return CorrectionStatus(disponivel=pipeline.provider.enabled, versao_regras=pipeline.rules.version)


@router.post("", response_model=GradingResult)
def create_correction(
    essay: EssayInput,
    request: Request,
    user: User = Depends(deps.get_verified_user),
    pipeline: GradingPipeline = Depends(_pipeline),
    limits: RateLimits = Depends(deps.get_rate_limits),
) -> GradingResult:
    if not pipeline.provider.enabled:
        raise _UNAVAILABLE
    limits.enforce(limits.grading_day_by_user, user.id)
    limits.enforce(limits.grading_hour_by_user, user.id)

    guard = request.app.state.grading_in_flight
    if not guard.acquire(user.id):
        raise ApiError(409, "correction_in_progress", "Já existe uma correção em andamento. Aguarde terminar.")
    started = time.monotonic()
    # Logs só com metadados: nunca o texto da redação, o tema ou os motivadores.
    try:
        result = pipeline.grade(essay)
    except ProviderUnavailable:
        logger.warning("correction.unavailable user=%s", user.id)
        raise _UNAVAILABLE from None
    except GradingFailure as error:
        logger.warning("correction.failed user=%s code=%s", user.id, error.code)
        raise ApiError(502, "grading_invalid_output", error.message) from None
    except ProviderError:
        logger.warning("correction.provider_error user=%s", user.id)
        raise ApiError(502, "grading_failed", "A correção falhou. Tente novamente em instantes.") from None
    finally:
        guard.release(user.id)

    logger.info(
        "correction.done user=%s status=%s chars=%d calls=%d latency_ms=%d total_ms=%d review=%s config=%s",
        user.id,
        result.status,
        len(essay.texto),
        result.uso.chamadas,
        result.uso.latencia_ms,
        int((time.monotonic() - started) * 1000),
        result.revisao_recomendada,
        result.versoes.configuracao,
    )
    return result
