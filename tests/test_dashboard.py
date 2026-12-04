"""Regression tests for the shared demo and the optional private research data."""
import io
import json
import pickle
import zipfile

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import research_dashboard
from app import ABOUT, PERFORMANCE, QUIZ, RECOMMENDATIONS, RESEARCH, RISK, PROJECT_FILES, build_project_archive
from assessment import predict_profile, revision
from research_dashboard import SNAPSHOT, SURVEY, load_research, summarize_research
from train_and_visualize import FEATURES, ROOT, SCENARIOS, read_survey, scenario_correct, score_values, train


@pytest.fixture(scope="module")
def model():
    return pickle.loads((ROOT / "scam_shield_model.pkl").read_bytes())


@pytest.fixture
def app():
    return check(AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run())


def check(app):
    assert not app.exception, [error.message for error in app.exception]
    return app


def visit(app, page):
    return check(app.radio(key="section").set_value(page).run())


def press(app, label):
    return check(next(button for button in app.button if button.label == label).click().run())


def metric_values(app):
    return {metric.label: metric.value for metric in app.metric}


def sample_profile(model, high=False):
    profile = {field: model["options"][field][0] for field in FEATURES}
    if high:
        profile.update({
            "Confidence level": "Very Confident (I can spot any scam)",
            "Public Wi-Fi usage": "Frequently", "Third-party APK installation": "Yes",
            "URL check frequency": "Rarely / Never", "PIN reuse": "Yes, for most apps",
        })
    return profile


def select_profile(app, profile):
    for field in app.selectbox:
        field.set_value(profile[field.label])
    return check(app.run())


def quiz_answers(model, correct):
    return tuple(
        next(answer for answer in model["options"][scenario] if scenario_correct(index, answer) == right)
        for index, (scenario, right) in enumerate(zip(SCENARIOS, correct, strict=True))
    )


def test_home_kpis_match_public_summary(app):
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    survey = snapshot["survey"]
    assert metric_values(app) == {
        "Total respondents": str(survey["respondents"]),
        "Survey questions": str(survey["questions"]),
        "Mean cognitive awareness": f"{survey['mean_cognitive']:.2f}/{len(SCENARIOS)}",
        "Fraud scenarios": str(len(SCENARIOS)),
        "Evaluated ML models": str(len(snapshot["evaluation"]["metrics"])),
    }


@pytest.mark.parametrize(("high", "label"), [(False, "Low Risk"), (True, "High Risk")])
def test_prediction_validation_and_reset(app, model, high, label):
    visit(app, RISK)
    assert all(widget.value is None for widget in app.selectbox)
    press(app, "Run assessment")
    assert any("all nine" in warning.value for warning in app.warning)
    profile = sample_profile(model, high)
    select_profile(app, profile)
    press(app, "Run assessment")
    risk, probability, unseen = app.session_state["prediction"]
    assert (risk, probability, unseen) == predict_profile(model, profile)
    assert risk == int(high)
    assert any(label in item.value for item in (app.warning if high else app.success))
    gauge = json.loads(app.get("plotly_chart")[0].proto.spec)
    assert gauge["data"][0]["values"][:2] == pytest.approx([probability * 100, (1 - probability) * 100])
    assert any("absent from training" in item.value for item in app.warning) == high
    check(app.selectbox(key="profile_field_3").set_value(model["options"][FEATURES[3]][1]).run())
    assert any("last submitted profile" in item.value for item in app.info)
    press(app, "Reset profile")
    assert all(widget.value is None for widget in app.selectbox)
    assert not app.get("plotly_chart")


def test_full_quiz_cvi_and_personalized_guidance(app, model):
    profile = sample_profile(model, high=True)
    answers = quiz_answers(model, [True, False, True, True, False])
    visit(app, RISK)
    select_profile(app, profile)
    press(app, "Run assessment")
    visit(app, QUIZ)
    assert next(button for button in app.button if button.label == "Next question").disabled
    for index, answer in enumerate(answers):
        assert any(item.value == f"Question {index + 1} of 5" for item in app.caption)
        assert "Cognitive awareness score" not in metric_values(app)
        check(app.radio(key=f"scenario_{index}").set_value(answer).run())
        if index == 1:
            press(app, "Back")
            visit(app, RECOMMENDATIONS)
            visit(app, QUIZ)
            assert app.radio(key="scenario_0").value == answers[0]
            press(app, "Next question")
        if index < len(answers) - 1:
            press(app, "Next question")
    press(app, "Submit quiz")
    assert len(app.expander) == len(SCENARIOS)
    expected = score_values(profile, answers)
    assert expected == dict(C_score=3, B_score=9, O_gap=2, CVI=15, Risk=1)
    metrics = metric_values(app)
    assert metrics["Cognitive awareness score"] == f"{expected['C_score']}/5"
    assert metrics["Final CVI"] == str(expected["CVI"])
    assert metrics["Behavioral risk score"] == str(expected["B_score"])
    assert metrics["Overconfidence penalty"] == str(expected["O_gap"])
    visit(app, RECOMMENDATIONS)
    assert any("Based on a reported habit and a missed quiz scenario" in item.value for item in app.caption)
    assert any("confidence-gap rule" in item.value for item in app.caption)
    visit(app, RISK)
    assert metric_values(app)["Final CVI"] == "15"
    visit(app, QUIZ)
    press(app, "Restart quiz")
    assert app.radio(key="scenario_0").value is None
    assert "Cognitive awareness score" not in metric_values(app)


@pytest.mark.parametrize(("correct", "cvi", "risk"), [(2, 6, 1), (3, 4, 0)])
def test_cvi_threshold(model, correct, cvi, risk):
    answers = quiz_answers(model, [index < correct for index in range(len(SCENARIOS))])
    assert score_values(sample_profile(model), answers) == dict(
        C_score=correct, B_score=0, O_gap=0, CVI=cvi, Risk=risk,
    )


def test_shared_copy_analytics_and_evaluation(app, monkeypatch):
    absent_survey = ROOT / "tests" / "missing-survey.csv"
    assert not absent_survey.exists()
    monkeypatch.setattr(research_dashboard, "SURVEY", absent_survey)
    visit(app, RESEARCH)
    assert not app.multiselect
    assert any("Published aggregate results" in item.value for item in app.caption)
    groups = {"Student profile": 3, "Payment habits": 6, "Fraud experience": 1, "Awareness and vulnerability": 4}
    for group, count in groups.items():
        check(app.radio(key="research_topic").set_value(group).run())
        assert len(app.get("plotly_chart")) == count
    visit(app, PERFORMANCE)
    evaluation = json.loads(SNAPSHOT.read_text(encoding="utf-8"))["evaluation"]
    for name, values in evaluation["metrics"].items():
        matrix = values["Confusion matrix"]
        tn, fp = matrix[0]
        fn, tp = matrix[1]
        assert tn + fp + fn + tp == evaluation["test"]
        assert tp + fn == evaluation["test_high_risk"]
        assert values["Precision"] == pytest.approx(tp / (tp + fp))
        assert values["Recall"] == pytest.approx(tp / (tp + fn))
        check(app.selectbox[0].set_value(name).run())
        assert len(app.get("plotly_chart")) == 3
        heatmap = json.loads(app.get("plotly_chart")[1].proto.spec)
        assert heatmap["data"][0]["z"] == matrix
    assert any("100%" in message.value and "11 held-out" in message.value for message in app.info)


@pytest.mark.skipif(not SURVEY.is_file(), reason="Requires authorized access to the private survey.")
def test_private_reproduction_and_filters(app, model):
    survey, scores = load_research(revision(SURVEY))
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    saved = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    regenerated, detailed = train(SURVEY, detailed=True)
    assert summarize_research(survey, scores) == snapshot["survey"]
    assert detailed == snapshot["evaluation"]
    for name, metrics in saved["metrics"].items():
        assert all(detailed["metrics"][name][key] == value for key, value in metrics.items())
    features = read_survey(SURVEY)[0][FEATURES]
    np.testing.assert_array_equal(model["pipeline"].predict(features), regenerated["pipeline"].predict(features))
    np.testing.assert_array_equal(model["pipeline"].predict_proba(features),
                                  regenerated["pipeline"].predict_proba(features))
    visit(app, RESEARCH)
    rare_age = survey["Age group"].value_counts().idxmin()
    age_filter = next(widget for widget in app.multiselect if widget.label == "Age group")
    check(age_filter.set_value([rare_age]).run())
    assert any("at least five" in item.value for item in app.info)
    assert not app.get("plotly_chart")


def test_shareable_downloads_exclude_participant_rows(app):
    visit(app, ABOUT)
    assert len(app.get("download_button")) == 4
    files = tuple((filename, revision(ROOT / filename)) for filename in PROJECT_FILES)
    bundle = build_project_archive(files)
    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == set(PROJECT_FILES)
        assert not any(name.lower().endswith(".csv") for name in archive.namelist())
        snapshot = json.loads(archive.read("research_summary.json"))
        survey = snapshot["survey"]
        assert len(survey["distributions"]) == 10
        assert all(sum(counts.values()) == survey["respondents"] for counts in survey["distributions"].values())
        assert sum(survey["cognitive_scores"].values()) == survey["respondents"]
        assert archive.read("app.py") == (ROOT / "app.py").read_bytes()
