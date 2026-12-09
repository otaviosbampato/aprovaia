import logging
import threading

from fastapi.testclient import TestClient

from app.grading.pipeline import GradingPipeline
from app.grading.schemas import GradingResult
from tests.conftest import ORIGIN, make_settings
from tests.fakes import MOTIVADORES, REDACAO, TEMA, BrokenProvider, FakeProvider, UnavailableProvider
from tests.helpers import create_user, login

PAYLOAD = {"texto": REDACAO, "tema": TEMA, "textos_motivadores": MOTIVADORES}


def use_provider(client: TestClient, provider: FakeProvider) -> None:
    client.app.state.grading_pipeline = GradingPipeline(provider)


def signed_in(client: TestClient, provider: FakeProvider | None = None, verify: bool = True) -> TestClient:
    create_user(client, verify=verify)
    assert login(client).status_code == 200
    if provider is not None:
        use_provider(client, provider)
    return client


def test_requires_authentication(client):
    use_provider(client, FakeProvider())
    response = client.post("/corrections", json=PAYLOAD)
    assert response.status_code == 401
    assert client.get("/corrections/status").status_code == 401


def test_requires_verified_email(client):
    signed_in(client, FakeProvider(), verify=False)
    response = client.post("/corrections", json=PAYLOAD)
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "email_not_verified"


def test_rejects_untrusted_origin(client):
    signed_in(client, FakeProvider())
    response = client.post("/corrections", json=PAYLOAD, headers={"Origin": "https://evil.test"})
    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "untrusted_origin"


def test_default_deployment_has_no_provider_and_answers_503(client):
    signed_in(client)
    assert client.get("/corrections/status").json() == {"disponivel": False, "versao_regras": "enem-2026.1"}
    response = client.post("/corrections", json=PAYLOAD)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "grading_unavailable"


def test_successful_correction_returns_contract(client):
    provider = FakeProvider()
    signed_in(client, provider)
    assert client.get("/corrections/status").json()["disponivel"] is True
    response = client.post("/corrections", json=PAYLOAD)
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    result = GradingResult.model_validate(response.json())
    assert result.nota_geral == 800 and len(result.competencias) == 5
    assert result.versoes.regras == "enem-2026.1"
    assert "aviso" in response.json()


def test_provider_unavailable_maps_to_503(client):
    signed_in(client, UnavailableProvider())
    response = client.post("/corrections", json=PAYLOAD)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "grading_unavailable"


def test_invalid_model_output_maps_to_502(client):
    provider = FakeProvider()
    provider.raw["C1"] = ["não é json", "também não"]
    signed_in(client, provider)
    response = client.post("/corrections", json=PAYLOAD)
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "grading_invalid_output"


def test_provider_error_maps_to_502(client):
    signed_in(client, BrokenProvider())
    response = client.post("/corrections", json=PAYLOAD)
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "grading_failed"


def test_input_validation(client):
    signed_in(client, FakeProvider())
    assert client.post("/corrections", json={**PAYLOAD, "texto": "   "}).status_code == 422
    assert client.post("/corrections", json={**PAYLOAD, "texto": "a" * 10_001}).status_code == 422
    assert client.post("/corrections", json={**PAYLOAD, "tema": ""}).status_code == 422
    assert client.post("/corrections", json={"tema": TEMA}).status_code == 422


def test_hourly_limit_per_user(tmp_path):
    from fastapi.testclient import TestClient

    from app.db.base import Base
    from app.main import create_app

    app = create_app(make_settings(tmp_path, grading_limit_per_hour=2))
    Base.metadata.create_all(app.state.database_engine)
    with TestClient(app, headers={"Origin": ORIGIN}) as test_client:
        signed_in(test_client, FakeProvider())
        assert test_client.post("/corrections", json=PAYLOAD).status_code == 200
        assert test_client.post("/corrections", json=PAYLOAD).status_code == 200
        blocked = test_client.post("/corrections", json=PAYLOAD)
        assert blocked.status_code == 429
        assert blocked.json()["detail"]["code"] == "rate_limited"
        assert "Retry-After" in blocked.headers


def test_unavailable_provider_does_not_consume_quota(client):
    signed_in(client)
    for _ in range(10):
        assert client.post("/corrections", json=PAYLOAD).status_code == 503
    use_provider(client, FakeProvider())
    assert client.post("/corrections", json=PAYLOAD).status_code == 200


def test_only_one_correction_in_flight_per_user(client):
    gate, entered = threading.Event(), threading.Event()

    class SlowProvider(FakeProvider):
        def complete(self, **kwargs):  # noqa: ANN003, ANN201
            entered.set()
            gate.wait(5)
            return super().complete(**kwargs)

    signed_in(client, SlowProvider())
    outcome: dict = {}

    def first() -> None:
        outcome["first"] = client.post("/corrections", json=PAYLOAD)

    worker = threading.Thread(target=first)
    worker.start()
    assert entered.wait(5)
    second = client.post("/corrections", json=PAYLOAD)
    gate.set()
    worker.join(10)
    assert second.status_code == 409
    assert second.json()["detail"]["code"] == "correction_in_progress"
    assert outcome["first"].status_code == 200
    assert client.post("/corrections", json=PAYLOAD).status_code == 200  # liberou o slot


def test_logs_never_contain_essay_text_theme_or_motivators(client, caplog):
    caplog.set_level(logging.DEBUG)
    provider = FakeProvider()
    provider.raw["C2"] = ["lixo", "lixo"]  # força logs de falha também
    signed_in(client, provider)
    client.post("/corrections", json=PAYLOAD)
    use_provider(client, FakeProvider())
    client.post("/corrections", json=PAYLOAD)
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert "correction." in logged
    for secret in (REDACAO[:40], TEMA, MOTIVADORES[:30], "obstáculos relevantes"):
        assert secret not in logged
