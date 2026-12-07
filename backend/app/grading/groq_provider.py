import httpx

from app.grading.provider import ProviderError, ProviderReply, ProviderUnavailable

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
_TIMEOUT_SECONDS = 60.0
# Modelos de raciocínio gastam tokens de raciocínio dentro de max_completion_tokens;
# sem essa folga a resposta JSON pode ser cortada e sair vazia.
_REASONING_ALLOWANCE = 2000
_UNAVAILABLE_STATUSES = {401, 403, 429}


class GroqProvider:
    name = "groq"
    enabled = True

    def __init__(self, *, api_key: str, model: str, client: httpx.Client | None = None) -> None:
        self.model = model
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._client = client or httpx.Client(timeout=_TIMEOUT_SECONDS)

    def complete(self, *, system: str, user: str, max_output_tokens: int) -> ProviderReply:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0,
            "reasoning_effort": "low",
            "max_completion_tokens": max_output_tokens + _REASONING_ALLOWANCE,
        }
        try:
            response = self._client.post(GROQ_CHAT_URL, json=payload, headers=self._headers)
        except httpx.TransportError as error:
            raise ProviderUnavailable("Não foi possível conectar à Groq.") from error

        status = response.status_code
        if status in _UNAVAILABLE_STATUSES or status >= 500:
            raise ProviderUnavailable(f"A Groq respondeu indisponível (HTTP {status}).")
        if status != 200:
            raise ProviderError(f"A Groq recusou a requisição (HTTP {status}).")

        try:
            data = response.json()
            text = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
        except (ValueError, KeyError, IndexError, TypeError) as error:
            raise ProviderError("A Groq devolveu uma resposta em formato inesperado.") from error

        return ProviderReply(
            text=text or "",
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
        )
