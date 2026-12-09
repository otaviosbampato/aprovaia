from app.core.config import Settings
from app.grading.groq_provider import GroqProvider
from app.grading.pipeline import GradingPipeline
from app.grading.provider import DisabledProvider, GradingProvider


def build_provider(settings: Settings) -> GradingProvider:
    if settings.grading_provider == "groq" and settings.groq_api_key is not None:
        return GroqProvider(
            api_key=settings.groq_api_key.get_secret_value(),
            model=settings.grading_model,
        )
    return DisabledProvider()


def build_pipeline(settings: Settings) -> GradingPipeline:
    return GradingPipeline(
        build_provider(settings),
        max_workers=settings.grading_max_workers,
        price_input_per_mtok=settings.grading_price_input_per_mtok,
        price_output_per_mtok=settings.grading_price_output_per_mtok,
    )
