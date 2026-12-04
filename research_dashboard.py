"""Anonymous survey summaries and reproducible model evaluation views."""
import json
from textwrap import wrap

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from assessment import revision
from dashboard_ui import AMBER, CYAN, GREEN, MUTED, horizontal_bars, show_chart
from train_and_visualize import (
    FEATURES, KEYS, LOSS_LOOKUP, RISK_THRESHOLD, ROOT, SCENARIOS, read_survey, score_values, train,
)

SURVEY = ROOT / "survey.csv"
SNAPSHOT = ROOT / "research_summary.json"

TOPICS = {
    "Student profile": (
        ("Age distribution", FEATURES[0], "This describes the age mix of the selected survey group."),
        ("Academic background", FEATURES[1], "Uneven representation can affect comparisons across streams."),
        ("Education level", FEATURES[2], "These counts show the mix of study levels in the selected group."),
    ),
    "Payment habits": (
        ("UPI usage frequency", FEATURES[3], "This measures self-reported daily transaction volume."),
        ("Cybersecurity confidence", FEATURES[4], "Confidence is self-reported. The quiz measures scenario recognition."),
        ("Public Wi-Fi usage", FEATURES[5], "The CVI assigns points for frequent or occasional public Wi-Fi use."),
        ("APK installation", FEATURES[6], "Reporting third-party APK installation adds three CVI points."),
        ("URL verification", FEATURES[7], "Infrequent URL verification contributes to behavioral risk."),
        ("Password and PIN reuse", FEATURES[8], "Reuse contributes points according to the reported extent."),
    ),
    "Fraud experience": (
        ("Previous fraud experiences", "Victimization", "Responses cover the student or a close family member."),
    ),
}


@st.cache_data
def load_research(survey_revision):
    survey, _ = read_survey(SURVEY)
    if survey.empty:
        raise ValueError("The survey has no completed rows.")
    scores = pd.DataFrame.from_records(
        score_values(row, [row[name] for name in SCENARIOS]) for row in survey.to_dict("records")
    )
    return survey, scores


@st.cache_data
def load_evaluation(survey_revision):
    return train(SURVEY, detailed=True)[1]


@st.cache_data
def load_snapshot(snapshot_revision):
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def get_snapshot():
    return load_snapshot(revision(SNAPSHOT))


def get_research():
    try:
        return load_research(revision(SURVEY))
    except (OSError, ValueError):
        st.warning("Survey summaries are unavailable. Restore a complete survey.csv to view the research data.")
        return None


def get_evaluation():
    try:
        survey_revision = revision(SURVEY)
        if survey_revision is not None:
            return load_evaluation(survey_revision)
        return get_snapshot()["evaluation"]
    except (OSError, ValueError, KeyError):
        st.warning("The evaluation is unavailable. Restore the aggregate summary or a valid private survey.")
        return None


def scenario_counts(survey):
    return pd.Series({
        name: int(survey[name].str.contains(key, case=False, regex=False).sum())
        for name, key in zip(SCENARIOS, KEYS, strict=True)
    })


def summarize_research(survey, scores):
    """Count one response category at a time. No respondent records or cross-tabulations."""
    distributions = {}
    for group in TOPICS.values():
        for _, field, _ in group:
            values = survey[field]
            if field == "Victimization":
                values = values.str.casefold().map(LOSS_LOOKUP).fillna("Other response")
            distributions[field] = values.value_counts().to_dict()
    return {
        "respondents": len(survey), "questions": len(survey.columns),
        "mean_cognitive": float(scores["C_score"].mean()),
        "scenario_correct": scenario_counts(survey).to_dict(),
        "distributions": distributions,
        "cognitive_scores": {str(score): int(count) for score, count
                             in scores["C_score"].value_counts().sort_index().items()},
        "very_confident": int(survey[FEATURES[4]].str.contains("very confident", case=False, regex=False).sum()),
        "penalized": int(scores["O_gap"].gt(0).sum()),
        "high_risk": int(scores["Risk"].sum()),
    }


def get_home_summary():
    if SURVEY.is_file():
        research = get_research()
        return summarize_research(*research) if research is not None else None
    try:
        return get_snapshot()["survey"]
    except (OSError, ValueError, KeyError):
        st.warning("Survey summaries are unavailable. Restore the aggregate summary to view the research data.")
        return None


def research_filters(survey):
    columns = st.columns(3)
    selected = survey
    for column, field in zip(columns, (FEATURES[1], FEATURES[0], FEATURES[2]), strict=True):
        with column:
            selections = st.multiselect(field, sorted(survey[field].unique()), placeholder="All categories")
        if selections:
            selected = selected[selected[field].isin(selections)]
    return selected


def render_analytics():
    st.title("Research Analytics")
    if SURVEY.is_file():
        st.caption("Filters apply to every aggregate chart on this page.")
        research = get_research()
        if research is None:
            return
        survey, all_scores = research
        selected = research_filters(survey)
        n = len(selected)
        st.write(f"**{n} of {len(survey)} respondents** match the filters.")
        if n == 0:
            st.info("No responses match these filters. Clear a filter to broaden the selection.")
            return
        if n < 5:
            st.info("Chart breakdowns are available for groups of at least five respondents.")
            return
        summary = summarize_research(selected, all_scores.loc[selected.index])
    else:
        summary = get_home_summary()
        if summary is None:
            return
        st.caption(f"Published aggregate results for {summary['respondents']} respondents. "
                   "Subgroup filters require the private survey file.")
    n = summary["respondents"]
    topic = st.radio("Chart group", [*TOPICS, "Awareness and vulnerability"], horizontal=True,
                     key="research_topic")
    if topic == "Awareness and vulnerability":
        render_awareness(summary)
        return
    for title, field, context in TOPICS[topic]:
        counts = pd.Series(summary["distributions"][field]).sort_values(ascending=False, kind="stable")
        leading = ", ".join(str(item) for item in counts[counts.eq(counts.iloc[0])].index)
        interpretation = f"Most reported: {leading} ({counts.iloc[0]}/{n} each). {context}"
        distribution(title, counts, interpretation)


def distribution(title, counts, interpretation):
    labels = ["<br>".join(wrap(str(label), width=24)) for label in counts.index]
    with st.container(border=True):
        st.subheader(title)
        fig = horizontal_bars(labels, counts)
        show_chart(fig, title, f"{title}. Counts by response category.", height=max(240, 58 * len(counts) + 70))
        st.caption(interpretation)


def render_awareness(summary):
    n = summary["respondents"]
    counts = pd.Series(summary["scenario_correct"])
    weakest = ", ".join(counts[counts.eq(counts.min())].index)
    strongest = ", ".join(counts[counts.eq(counts.max())].index)
    percentages = counts.div(n).mul(100)
    with st.container(border=True):
        st.subheader("Scenario-wise accuracy")
        fig = horizontal_bars(counts.index, percentages, percent=True, axis="Correct responses")
        fig.update_traces(customdata=counts.tolist(),
                          hovertemplate="%{y}<br>%{customdata} correct · %{x:.1f}%<extra></extra>")
        show_chart(fig, "scenario_accuracy", "Percentage of respondents scoring correctly on each scenario.")
        st.caption(f"Lowest recognition: {weakest} ({counts.min()}/{n}). "
                   f"Highest recognition: {strongest} ({counts.max()}/{n}).")

    distribution("Cognitive score distribution", pd.Series(summary["cognitive_scores"]),
                 f"Mean awareness was {summary['mean_cognitive']:.2f}/{len(SCENARIOS)} correct per respondent.")
    penalty = summary["penalized"]
    confident = summary["very_confident"]
    distribution("Overconfidence gap", pd.Series({"No penalty": n - penalty, "Two-point penalty": penalty}),
                 f"{penalty} of {confident} Very Confident respondents "
                 "answered at most three questions correctly." if confident
                 else "No respondent in this group selected Very Confident.")
    high = summary["high_risk"]
    distribution("CVI-based vulnerability distribution",
                 pd.Series({"Low Risk": n - high, "High Risk": high}),
                 f"{high}/{n} ({high/n:.1%}) met the study’s High Risk threshold of CVI ≥ {RISK_THRESHOLD}.")


def render_performance():
    st.title("Machine Learning Performance")
    results = get_evaluation()
    if results is None:
        return
    st.caption("The original classifiers were evaluated on the same stratified 70/30 split. "
               "Precision, recall and F1 use High Risk as the positive class.")
    metrics = results["metrics"]
    rf = metrics["Random Forest"]["Accuracy"]
    st.info(f"Random Forest matched {rf:.0%} of the rule-derived CVI labels on just "
            f"{results['test']} held-out survey records. The study measured agreement with those labels. "
            "It did not verify future fraud outcomes.")
    for column, (name, values) in zip(st.columns(len(metrics)), metrics.items(), strict=True):
        column.metric(name, f"{values['Accuracy']:.2%}", help="Held-out accuracy", border=True)

    st.subheader("Model comparison")
    metrics_order = ("Accuracy", "Precision", "Recall", "F1-Score")
    comparison = go.Figure()
    for metric, color in zip(metrics_order, (CYAN, GREEN, AMBER, MUTED), strict=True):
        comparison.add_bar(
            name=metric, x=list(metrics), y=[100 * values[metric] for values in metrics.values()],
            marker_color=color, hovertemplate="%{x}<br>%{fullData.name}: %{y:.2f}%<extra></extra>",
        )
    comparison.update_yaxes(title="Held-out score", ticksuffix="%", range=[0, 105])
    show_chart(comparison, "model_comparison", "Comparison of accuracy, precision, recall and F1 by model.")
    table = pd.DataFrame([
        {"Model": name, **{metric: f"{values[metric]:.2%}" for metric in metrics_order}}
        for name, values in metrics.items()
    ])
    st.dataframe(table, hide_index=True)

    st.subheader("Confusion matrix")
    model = st.selectbox("Evaluated model", list(metrics), index=list(metrics).index("Random Forest"))
    matrix = metrics[model]["Confusion matrix"]
    labels = ["Low Risk", "High Risk"]
    heatmap = go.Figure(go.Heatmap(
        z=matrix, x=labels, y=labels, text=matrix, texttemplate="%{text}",
        colorscale=[[0, "#102139"], [1, "#047c79"]], showscale=False,
        hovertemplate="Actual %{y}<br>Predicted %{x}<br>%{z} records<extra></extra>",
    ))
    heatmap.update_xaxes(title="Predicted class")
    heatmap.update_yaxes(title="Actual CVI class", autorange="reversed")
    show_chart(heatmap, "confusion_matrix", f"Confusion matrix for {model}.")
    st.caption(f"{matrix[0][1]} false positives and {matrix[1][0]} false negatives on the held-out split.")

    st.subheader("Training and testing distribution")
    train_high = results["high_risk"] - results["test_high_risk"]
    test_high = results["test_high_risk"]
    split = go.Figure()
    split.add_bar(name="Low Risk", x=["Training", "Testing"],
                  y=[results["train"] - train_high, results["test"] - test_high], marker_color=CYAN)
    split.add_bar(name="High Risk", x=["Training", "Testing"],
                  y=[train_high, test_high], marker_color=AMBER)
    split.update_layout(barmode="stack")
    split.update_yaxes(title="Survey records", dtick=1)
    show_chart(split, "evaluation_split", "Counts by partition and CVI-defined risk label.", height=275)
    st.caption(f"The encoder and classifiers were fitted on {results['train']} training records. "
               f"The other {results['test']} records were held out for evaluation.")


def export_snapshot():
    survey_revision = revision(SURVEY)
    summary = summarize_research(*load_research(survey_revision))
    snapshot = {"survey": summary, "evaluation": load_evaluation(survey_revision)}
    SNAPSHOT.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    export_snapshot()
