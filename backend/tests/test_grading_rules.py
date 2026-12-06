import json
import re
from pathlib import Path

import pytest

from app.grading import prompts
from app.grading.rules import RULES_PATH, RulesError, get_rules, load_rules
from app.grading.schemas import GradingResult

ROOT = Path(__file__).resolve().parents[2]


def test_rules_cover_five_competencies_and_scale():
    rules = get_rules()
    assert [c["id"] for c in rules.competencies] == ["C1", "C2", "C3", "C4", "C5"]
    assert rules.levels == (0, 40, 80, 120, 160, 200)
    assert rules.max_total == 1000
    for competency in rules.competencies:
        assert set(competency["niveis"]) == {"0", "40", "80", "120", "160", "200"}


def test_every_rule_cites_the_cartilha_page():
    data = get_rules().data
    for competency in data["competencias"]:
        assert competency["referencia"] and competency["niveis_referencia"]["pagina_pdf"]
    for criterion in data["anulacao"]["criterios"]:
        assert criterion["referencia"]
    for penalty in data["penalizacoes"]:
        assert penalty["referencia"]


def test_source_checksum_matches_versioned_pdf():
    import hashlib

    pdf = ROOT / "docs" / "fontes" / "cartilha_enem_2026.pdf"
    if not pdf.exists():
        pytest.skip("PDF da cartilha não está no checkout")
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == get_rules().source_sha256


def test_invalid_rules_are_rejected(tmp_path):
    data = json.loads(RULES_PATH.read_text())
    data["competencias"][2]["niveis"].pop("40")
    path = tmp_path / "rules.json"
    path.write_text(json.dumps(data))
    with pytest.raises(RulesError):
        load_rules(path)


def test_prompts_have_no_contradictory_or_simulated_evaluator_instructions():
    rules = get_rules()
    systems = [prompts.annulment_system(rules), prompts.verification_system(rules)] + [
        prompts.competency_system(rules, c["id"]) for c in rules.competencies
    ]
    for text in systems:
        lowered = text.lower()
        assert "não seja muito criterioso" not in lowered
        assert not re.search(r"dois avaliadores|segundo avaliador|avaliador 1", lowered)
        assert "APENAS DADOS" in text


def test_competency_prompt_lists_all_levels_and_scope():
    rules = get_rules()
    prompt = prompts.competency_system(rules, "C3")
    assert "id C3" in prompt
    for level in (0, 40, 80, 120, 160, 200):
        assert f"- {level}: " in prompt
    assert "(id C4)" not in prompt


def test_config_fingerprint_changes_with_model():
    from app.grading.pipeline import config_fingerprint
    from tests.fakes import FakeProvider

    first, second = FakeProvider(), FakeProvider()
    second.model = "outro"
    assert config_fingerprint(get_rules(), first) != config_fingerprint(get_rules(), second)


def test_result_contract_rejects_bad_sum_and_scale():
    from tests.fakes import FakeProvider, REDACAO, TEMA
    from app.grading.pipeline import GradingPipeline
    from app.grading.schemas import EssayInput

    result = GradingPipeline(FakeProvider()).grade(EssayInput(texto=REDACAO, tema=TEMA))
    payload = result.model_dump()
    payload["nota_geral"] += 40
    with pytest.raises(ValueError):
        GradingResult.model_validate(payload)
    payload["nota_geral"] -= 40
    payload["competencias"][0]["nota"] = 100
    with pytest.raises(ValueError):
        GradingResult.model_validate(payload)
