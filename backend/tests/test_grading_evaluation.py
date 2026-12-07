import json
from pathlib import Path

import pytest

from app.grading.evaluation import (
    Case,
    Label,
    compute_metrics,
    load_cases,
    load_predictions,
    main,
    percentile,
    render_markdown,
    run_dataset,
)
from app.grading.pipeline import GradingPipeline
from tests.fakes import FRASE_ACESSO, FakeProvider, competency, signals

DATASET = Path(__file__).resolve().parents[1] / "evaluation" / "synthetic_annulment.jsonl"


def labeled_case(case_id: str, notas: dict[str, int] | None, **label) -> Case:  # noqa: ANN003
    from tests.fakes import MOTIVADORES, REDACAO, TEMA

    return Case(
        id=case_id,
        origem="especialista",
        licenca="teste",
        tema=TEMA,
        textos_motivadores=MOTIVADORES,
        texto=REDACAO,
        rotulo=Label(anulada=False, notas=notas, **label),
    )


def predictions_for(cases: list[Case], provider: FakeProvider) -> dict:
    return {p.id: p for p in run_dataset(GradingPipeline(provider), cases)}


def test_percentile_nearest_rank():
    assert percentile([], 50) is None
    assert percentile([10, 20, 30, 40], 50) == 20
    assert percentile([10, 20, 30, 40], 95) == 40
    assert percentile([5], 95) == 5


def test_synthetic_dataset_is_valid_and_flagged_as_synthetic():
    cases = load_cases(DATASET)
    assert len(cases) == 8
    assert {case.origem for case in cases} == {"sintetica"}
    assert all("sem dados pessoais reais" in case.licenca for case in cases)


def test_rule_based_annulments_and_controls_on_synthetic_set():
    cases = load_cases(DATASET)
    metrics = compute_metrics(cases, predictions_for(cases, FakeProvider()))
    annulment = metrics["anulacao"]
    assert annulment["falsa_anulacao_taxa"] == 0.0
    assert annulment["anulacao_perdida_ids"] == ["sint-006", "sint-007", "sint-008"]  # só um modelo real detecta
    assert annulment["anulacao_perdida_taxa"] == 0.5
    assert annulment["motivo_divergente_ids"] == []
    assert metrics["competencias"]["C1"]["mae"] is None
    warnings = " ".join(metrics["avisos"])
    assert "Amostra insuficiente" in warnings and "sintético" in warnings and "MAE e concordância não foram calculados" in warnings


def test_false_annulment_is_counted():
    cases = [labeled_case("a", None), labeled_case("b", None)]
    provider = FakeProvider(annulment=signals(parte_desconectada={"presente": True, "confianca": "alta", "evidencia": FRASE_ACESSO}))
    metrics = compute_metrics(cases, predictions_for(cases, provider))
    assert metrics["anulacao"]["falsa_anulacao_taxa"] == 1.0
    assert metrics["anulacao"]["falsa_anulacao_ids"] == ["a", "b"]


def test_mae_agreement_and_distribution_per_competency():
    cases = [
        labeled_case("a", {"C1": 200, "C2": 160, "C3": 120, "C4": 160, "C5": 40}),
        labeled_case("b", {"C1": 160, "C2": 160, "C3": 160, "C4": 80, "C5": 160}),
    ]
    metrics = compute_metrics(cases, predictions_for(cases, FakeProvider()))  # modelo sempre dá 160
    c1, c3, c4, c5 = (metrics["competencias"][k] for k in ("C1", "C3", "C4", "C5"))
    assert c1["n"] == 2 and c1["mae"] == 20.0 and c1["vies_medio"] == -20.0
    assert c1["concordancia_exata"] == 0.5 and c1["concordancia_ate_um_nivel"] == 1.0
    assert c3["mae"] == 20.0
    assert c4["mae"] == 40.0 and c4["concordancia_ate_um_nivel"] == 0.5  # 160 vs 80 são 2 níveis
    assert c5["mae"] == 60.0 and c5["concordancia_ate_um_nivel"] == 0.5
    assert c1["distribuicao_prevista"]["160"] == 2 and c1["distribuicao_prevista"]["200"] == 0
    assert metrics["nota_geral"] == {"n": 2, "mae": 100.0}  # |800-680|=120 e |800-720|=80


def test_false_tangential_rate():
    cases = [labeled_case("a", None, tangenciamento=False), labeled_case("b", None, tangenciamento=True)]
    provider = FakeProvider(annulment=signals(tangenciamento={"presente": True, "confianca": "alta", "evidencia": FRASE_ACESSO}))
    metrics = compute_metrics(cases, predictions_for(cases, provider))
    assert metrics["tangenciamento"] == {"n_rotulados": 2, "falso_tangenciamento_taxa": 1.0}


def test_operational_metrics_from_usage():
    cases = [labeled_case("a", None), labeled_case("b", None)]
    provider = FakeProvider()
    provider.raw["C1"] = ["lixo"]
    pipeline = GradingPipeline(provider, price_input_per_mtok=3.0, price_output_per_mtok=15.0)
    predictions = {p.id: p for p in run_dataset(pipeline, cases)}
    metrics = compute_metrics(cases, predictions)
    assert metrics["n_com_resultado"] == 2
    assert metrics["json_invalido_taxa_por_chamada"] == round(1 / 15, 4)  # 7 + 7 chamadas + 1 repetição
    assert metrics["custo_por_correcao_usd"]["n_com_custo"] == 2
    assert metrics["cobertura_evidencias"] == 1.0
    assert metrics["latencia_ms"]["n"] == 2 and metrics["latencia_ms"]["p95"] is not None


def test_failed_corrections_are_reported_not_hidden():
    cases = [labeled_case("a", None)]
    provider = FakeProvider()
    provider.raw["C1"] = ["lixo", "lixo"]
    metrics = compute_metrics(cases, predictions_for(cases, provider))
    assert metrics["falhas"] == {"invalid_output": 1}
    assert metrics["taxa_falha_correcao"] == 1.0
    assert metrics["n_com_resultado"] == 0


def test_dataset_label_validation(tmp_path):
    bad = {"id": "x", "origem": "sintetica", "tema": "tema qualquer", "texto": "t", "rotulo": {"anulada": False, "notas": {"C1": 150}}}
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError):
        load_cases(path)
    duplicated = Path(tmp_path / "dup.jsonl")
    line = DATASET.read_text(encoding="utf-8").splitlines()[0]
    duplicated.write_text(line + "\n" + line + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_cases(duplicated)


def test_cli_run_then_score_roundtrip(tmp_path, capsys):
    predictions = tmp_path / "pred.jsonl"
    assert main(["run", "--dataset", str(DATASET), "--provider", "tests.fakes:FakeProvider", "--out", str(predictions), "--limit", "5"]) == 0
    assert len(load_predictions(predictions)) == 5
    out_json, out_md = tmp_path / "m.json", tmp_path / "m.md"
    assert main(["score", "--dataset", str(DATASET), "--predictions", str(predictions), "--out-json", str(out_json), "--out-md", str(out_md)]) == 0
    assert json.loads(out_json.read_text())["n_com_resultado"] == 5
    report = out_md.read_text()
    assert "Amostra insuficiente" in report and "Não medido" in report
    assert "# Relatório de avaliação da correção" in capsys.readouterr().out


def test_report_renders_without_data():
    metrics = compute_metrics([], {})
    assert "n/d" in render_markdown(metrics)
