from dataclasses import dataclass
from typing import Protocol


class ProviderError(Exception):
    """Falha do provedor de IA que não deve ser repetida automaticamente."""


class ProviderUnavailable(ProviderError):
    """Provedor fora do ar, sem credencial, sem cota ou com timeout."""


@dataclass(frozen=True)
class ProviderReply:
    text: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class GradingProvider(Protocol):
    """Contrato mínimo exigido de qualquer provedor de IA."""

    name: str
    model: str
    enabled: bool

    def complete(self, *, system: str, user: str, max_output_tokens: int) -> ProviderReply: ...


class DisabledProvider:
    name = "disabled"
    model = "none"
    enabled = False

    def complete(self, *, system: str, user: str, max_output_tokens: int) -> ProviderReply:
        raise ProviderUnavailable("Nenhum provedor de IA configurado.")
