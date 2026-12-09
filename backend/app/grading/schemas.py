from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.grading.rules import COMPETENCY_IDS, get_rules

_LIMITS = get_rules().heuristics["limites_entrada"]
LEVELS = get_rules().levels
Confidence = Literal["baixa", "media", "alta"]

DISCLAIMER = (
    "Avaliação assistida por inteligência artificial, com finalidade educacional. "
    "Não é a nota oficial do Enem, não simula a banca e pode conter erros: use como segunda opinião."
)


class EssayInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    texto: str = Field(min_length=1, max_length=_LIMITS["max_caracteres_redacao"])
    tema: str = Field(min_length=3, max_length=_LIMITS["max_caracteres_tema"])
    textos_motivadores: str = Field(default="", max_length=_LIMITS["max_caracteres_textos_motivadores"])


class _Stage(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Signal(_Stage):
    criterio: str
    presente: bool
    confianca: Confidence = "baixa"
    evidencia: str = Field(default="", max_length=600)
    justificativa: str = Field(default="", max_length=800)


class AnnulmentStage(_Stage):
    sinais: list[Signal]


class Evidence(_Stage):
    trecho: str = Field(min_length=1, max_length=600)
    comentario: str = Field(default="", max_length=600)


class CompetencyStage(_Stage):
    nivel: int
    justificativa: str = Field(min_length=1, max_length=1500)
    evidencias: list[Evidence] = Field(default_factory=list, max_length=8)
    pontos_fortes: list[str] = Field(default_factory=list, max_length=5)
    melhorias: list[str] = Field(default_factory=list, max_length=5)
    confianca: Confidence = "media"
    desrespeita_direitos_humanos: bool = False
    trecho_direitos_humanos: str = Field(default="", max_length=600)

    @field_validator("nivel")
    @classmethod
    def level_on_scale(cls, value: int) -> int:
        if value not in LEVELS:
            raise ValueError(f"nível {value} fora da escala {LEVELS}")
        return value


class Inconsistency(_Stage):
    competencia: str
    motivo: str = Field(max_length=800)

    @field_validator("competencia")
    @classmethod
    def known_competency(cls, value: str) -> str:
        if value not in COMPETENCY_IDS:
            raise ValueError("competência desconhecida")
        return value


class VerificationStage(_Stage):
    inconsistencias: list[Inconsistency] = Field(default_factory=list, max_length=10)


class Adjustment(BaseModel):
    regra: str
    de: int
    para: int
    motivo: str


class CompetencyResult(BaseModel):
    id: str
    nome: str
    nota: int
    justificativa: str
    evidencias: list[Evidence]
    pontos_fortes: list[str]
    melhorias: list[str]
    confianca: Confidence
    ajustes: list[Adjustment] = Field(default_factory=list)


class Annulment(BaseModel):
    criterio: str
    descricao: str
    evidencia: str = ""
    origem: Literal["regra", "modelo"]


class Versions(BaseModel):
    regras: str
    cartilha_sha256: str
    pipeline: str
    configuracao: str
    provedor: str
    modelo: str


class Usage(BaseModel):
    chamadas: int
    tokens_entrada: int | None
    tokens_saida: int | None
    latencia_ms: int
    json_invalido: int
    custo_estimado_usd: float | None = None


class GradingResult(BaseModel):
    status: Literal["avaliada", "anulada"]
    nota_geral: int
    competencias: list[CompetencyResult]
    anulacao: Annulment | None = None
    alertas: list[str] = Field(default_factory=list)
    revisao_recomendada: bool = False
    aviso: str = DISCLAIMER
    versoes: Versions
    uso: Usage

    @model_validator(mode="after")
    def enforce_contract(self) -> "GradingResult":
        if self.status == "anulada":
            if self.nota_geral != 0 or self.competencias or self.anulacao is None:
                raise ValueError("redação anulada exige nota 0, sem competências e com motivo")
            return self
        if self.anulacao is not None:
            raise ValueError("redação avaliada não pode ter anulação")
        if tuple(item.id for item in self.competencias) != COMPETENCY_IDS:
            raise ValueError("resultado deve ter C1..C5 em ordem")
        if any(item.nota not in LEVELS for item in self.competencias):
            raise ValueError("nota de competência fora da escala")
        if self.nota_geral != sum(item.nota for item in self.competencias):
            raise ValueError("nota_geral difere da soma das competências")
        return self
