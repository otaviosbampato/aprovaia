import json
import re
import threading

from app.grading.provider import ProviderError, ProviderReply, ProviderUnavailable

TEMA = "Desafios para a valorização da leitura no Brasil"
MOTIVADORES = (
    "Texto I: O hábito da leitura enfrenta a concorrência das telas, e pesquisas mostram queda no "
    "número de leitores entre os jovens brasileiros nas últimas décadas."
)
REDACAO = (
    "A leitura é uma prática essencial para a formação cidadã, mas no Brasil ela ainda enfrenta "
    "obstáculos relevantes. Em primeiro lugar, o acesso desigual a livros limita a formação de "
    "leitores, pois muitas comunidades não possuem bibliotecas nem livrarias. Além disso, a escola "
    "nem sempre estimula o prazer de ler, já que a leitura costuma ser tratada apenas como "
    "obrigação para as provas, o que afasta os estudantes. Dessa forma, é necessário que o "
    "Ministério da Educação amplie o acervo das bibliotecas escolares por meio de parcerias com "
    "editoras, a fim de garantir livros acessíveis e promover o hábito da leitura em todo o país."
)
FRASE_PROPOSTA = "o Ministério da Educação amplie o acervo das bibliotecas escolares"
FRASE_ACESSO = "o acesso desigual a livros limita a formação de leitores"

STAGE_ANNULMENT = "detectar sinais de anulação"
STAGE_VERIFICATION = "verificação cruzada"


def stage_of(system: str) -> str:
    if STAGE_ANNULMENT in system:
        return "annulment"
    if STAGE_VERIFICATION in system:
        return "verification"
    match = re.search(r"\(id (C[1-5])\)", system)
    assert match, "prompt de etapa desconhecida"
    return match.group(1)


def signals(**present: dict) -> dict:
    """Todos os critérios ausentes, exceto os informados: {"tangenciamento": {...}}."""
    ids = ["fuga_total_tema", "nao_dissertativo_argumentativo", "improperios", "parte_desconectada", "identificacao", "tangenciamento"]
    items = []
    for criterion in ids:
        base = {"criterio": criterion, "presente": False, "confianca": "alta", "evidencia": "", "justificativa": ""}
        base.update(present.get(criterion, {}))
        items.append(base)
    return {"sinais": items}


def competency(level: int = 160, **extra) -> dict:  # noqa: ANN003
    data = {
        "nivel": level,
        "justificativa": "Justificativa de teste.",
        "evidencias": [{"trecho": FRASE_ACESSO, "comentario": "ilustra"}],
        "pontos_fortes": ["Clareza"],
        "melhorias": ["Aprofundar"],
        "confianca": "alta",
    }
    data.update(extra)
    return data


class FakeProvider:
    name = "fake"
    model = "fake-model-1"
    enabled = True

    def __init__(self, **overrides) -> None:  # noqa: ANN003
        self.overrides: dict = overrides
        self.calls: list[tuple[str, str, str]] = []
        self.raw: dict[str, list[str]] = {}
        self.error: Exception | None = None
        self._lock = threading.Lock()

    def respond(self, stage: str):  # noqa: ANN201
        if stage in self.overrides:
            return self.overrides[stage]
        if stage == "annulment":
            return signals()
        if stage == "verification":
            return {"inconsistencias": []}
        return competency(160)

    def complete(self, *, system: str, user: str, max_output_tokens: int) -> ProviderReply:
        stage = stage_of(system)
        with self._lock:
            self.calls.append((stage, system, user))
            queue = self.raw.get(stage)
            raw = queue.pop(0) if queue else None
        if self.error is not None:
            raise self.error
        text = raw if raw is not None else json.dumps(self.respond(stage), ensure_ascii=False)
        return ProviderReply(text=text, input_tokens=1000, output_tokens=200)


class UnavailableProvider(FakeProvider):
    def complete(self, *, system: str, user: str, max_output_tokens: int) -> ProviderReply:
        raise ProviderUnavailable("fora do ar")


class BrokenProvider(FakeProvider):
    def complete(self, *, system: str, user: str, max_output_tokens: int) -> ProviderReply:
        raise ProviderError("erro")
