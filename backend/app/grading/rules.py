import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

RULES_PATH = Path(__file__).parent / "data" / "cartilha_enem_2026.json"
COMPETENCY_IDS = ("C1", "C2", "C3", "C4", "C5")


class RulesError(ValueError):
    pass


@dataclass(frozen=True)
class Rules:
    data: dict[str, Any]
    sha256: str

    @property
    def version(self) -> str:
        return self.data["versao_regras"]

    @property
    def levels(self) -> tuple[int, ...]:
        return tuple(self.data["escala"]["niveis"])

    @property
    def max_total(self) -> int:
        return self.data["escala"]["nota_maxima_redacao"]

    @property
    def competencies(self) -> list[dict[str, Any]]:
        return self.data["competencias"]

    def competency(self, competency_id: str) -> dict[str, Any]:
        for item in self.competencies:
            if item["id"] == competency_id:
                return item
        raise KeyError(competency_id)

    @property
    def annulment_criteria(self) -> list[dict[str, Any]]:
        return self.data["anulacao"]["criterios"]

    def annulment_description(self, criterion_id: str) -> str:
        for item in self.annulment_criteria:
            if item["id"] == criterion_id:
                return item["descricao"]
        raise KeyError(criterion_id)

    @property
    def heuristics(self) -> dict[str, Any]:
        return self.data["heuristicas_texto_digitado"]

    @property
    def tangential_cap(self) -> tuple[tuple[str, ...], int]:
        for item in self.data["penalizacoes"]:
            if item["id"] == "P_TANGENCIAMENTO":
                return tuple(item["competencias_limitadas"]), item["teto"]
        raise RulesError("penalização de tangenciamento ausente")

    @property
    def source_sha256(self) -> str:
        return self.data["fonte"]["sha256"]


def _validate(data: dict[str, Any]) -> None:
    levels = data["escala"]["niveis"]
    if levels != [0, 40, 80, 120, 160, 200]:
        raise RulesError("escala de níveis inesperada")
    if data["escala"]["nota_maxima_redacao"] != 5 * data["escala"]["nota_maxima_competencia"]:
        raise RulesError("nota máxima inconsistente com 5 competências")
    ids = tuple(item["id"] for item in data["competencias"])
    if ids != COMPETENCY_IDS:
        raise RulesError(f"competências esperadas {COMPETENCY_IDS}, encontradas {ids}")
    for item in data["competencias"]:
        if sorted(item["niveis"], key=int) != [str(level) for level in levels]:
            raise RulesError(f"{item['id']}: descritores não cobrem todos os níveis")
        if "niveis_referencia" not in item:
            raise RulesError(f"{item['id']}: falta a página de referência")


def load_rules(path: Path = RULES_PATH) -> Rules:
    raw = path.read_bytes()
    data = json.loads(raw)
    _validate(data)
    return Rules(data=data, sha256=hashlib.sha256(raw).hexdigest())


@lru_cache
def get_rules() -> Rules:
    return load_rules()
