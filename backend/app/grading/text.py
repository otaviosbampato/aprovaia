import re
import unicodedata
from dataclasses import dataclass

from app.grading.rules import Rules

_WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*", re.UNICODE)
_ELLIPSIS = re.compile(r"\[\s*\.\.\.\s*\]|\.{3,}|…")
_QUOTES = "\"'“”‘’«»"

_STOPWORDS = {
    "pt": frozenset(
        "de que o a e do da em para com não uma os as dos das um por se na no mais como mas ao aos à é "
        "são foi seu sua pelo pela também muito ou há já ser está isso essa esse entre sobre pode têm tem "
        "seus suas nos nas quando até ainda onde porque pois então".split()
    ),
    "en": frozenset(
        "the of and to in is that for it as with was on are be this by an or from have not but at which "
        "their should must all they we you can will would there been has had were what when who more".split()
    ),
    "es": frozenset(
        "de que la el en y los se no por con para una un las es del al más pero muy también está son "
        "su sus como lo le ya porque sobre entre hay ser fue esta este".split()
    ),
}


def normalize(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text).casefold()
    return " ".join(folded.split())


def words(text: str) -> list[str]:
    return [match.group(0) for match in _WORD.finditer(normalize(text))]


def quote_in_text(quote: str, normalized_essay: str) -> bool:
    """A citação precisa existir no texto. Reticências dividem a citação em trechos."""
    parts = [normalize(part).strip(_QUOTES + " .,;:") for part in _ELLIPSIS.split(quote)]
    parts = [part for part in parts if len(part) >= 3]
    return bool(parts) and all(part in normalized_essay for part in parts)


def _mostly_foreign(essay_words: list[str]) -> bool:
    hits = {lang: sum(1 for word in essay_words if word in stop) for lang, stop in _STOPWORDS.items()}
    return max(hits["en"], hits["es"]) > hits["pt"]


def copied_word_count(essay_words: list[str], source_words: list[str], window: int) -> int:
    if len(source_words) < window or len(essay_words) < window:
        return 0
    source_windows = {tuple(source_words[i : i + window]) for i in range(len(source_words) - window + 1)}
    covered = [False] * len(essay_words)
    for i in range(len(essay_words) - window + 1):
        if tuple(essay_words[i : i + window]) in source_windows:
            for j in range(i, i + window):
                covered[j] = True
    return sum(covered)


@dataclass(frozen=True)
class RuleAnnulment:
    criterio: str


@dataclass(frozen=True)
class Adequacy:
    palavras: int
    palavras_proprias: int
    proporcao_copiada: float
    anulacao: RuleAnnulment | None
    alertas: tuple[str, ...]


def assess_adequacy(rules: Rules, essay: str, motivators: str) -> Adequacy:
    """Etapa 1: checagens determinísticas e conservadoras (preferem não anular)."""
    heuristics = rules.heuristics
    essay_words = words(essay)
    total = len(essay_words)
    copied = copied_word_count(essay_words, words(motivators), heuristics["copia_janela_palavras"])
    own = total - copied
    alerts: list[str] = []

    if total == 0:
        return Adequacy(0, 0, 0.0, RuleAnnulment("em_branco"), ())
    if own < heuristics["minimo_palavras_texto_insuficiente"]:
        return Adequacy(total, own, copied / total, RuleAnnulment("texto_insuficiente"), ())
    if total >= heuristics["estrangeiro_minimo_palavras"] and _mostly_foreign(essay_words):
        return Adequacy(total, own, copied / total, RuleAnnulment("lingua_estrangeira"), ())

    if total < heuristics["alerta_texto_curto_palavras"]:
        alerts.append("Texto muito curto para uma redação do Enem: a avaliação tende a ser menos confiável.")
    if copied / total >= 0.2:
        alerts.append(
            f"Cerca de {round(100 * copied / total)}% do texto repete trechos dos textos motivadores."
        )
    return Adequacy(total, own, copied / total, None, tuple(alerts))
