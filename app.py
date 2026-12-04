"""SCAM-Shield Streamlit research dashboard."""
import io
import json
import zipfile

import streamlit as st

from assessment import render_quiz, render_recommendations, render_risk, revision
from dashboard_ui import BRAND, configure, hero
from generate_submission import AUTHOR, COLLEGE, PROGRAM, SCREENSHOTS, TITLE
from research_dashboard import get_evaluation, get_home_summary, render_analytics, render_performance
from train_and_visualize import CHARTS, FEATURES, ROOT, SCENARIOS

HOME = "Home Dashboard"
RISK = "Cyber Risk Assessment"
QUIZ = "Interactive Fraud Quiz"
RESEARCH = "Research Analytics"
PERFORMANCE = "Machine Learning Performance"
RECOMMENDATIONS = "Security Recommendations"
ABOUT = "About Project and Downloads"

DOWNLOADS = (
    ("Research report (Word)", "SCAM_Shield_Report.docx",
     "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    ("Presentation (PowerPoint)", "SCAM_Shield_Presentation.pptx",
     "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
    ("Streamlit entry point (Python)", "app.py", "text/x-python"),
)

PROJECT_FILES = (
    "app.py", "assessment.py", "dashboard_ui.py", "research_dashboard.py",
    ".streamlit/config.toml", "train_and_visualize.py", "generate_submission.py",
    "requirements.txt", "requirements-dev.txt", "README.md", "results.json",
    "research_summary.json", "scam_shield_model.pkl", "tests/test_dashboard.py",
    "docs/DEMONSTRATION_GUIDE.md", "docs/VIVA_QUESTIONS.md", "docs/PRIVATE_DATASET.md",
    "docs/system_architecture.png",
    *(f"docs/screenshots/{name}.png" for name, _, _ in SCREENSHOTS),
    *CHARTS, *(filename for _, filename, _ in DOWNLOADS if filename != "app.py"),
)


def navigate(page):
    st.session_state.section = page


def render_home():
    hero()
    with st.container(horizontal=True):
        st.button("Start risk assessment", type="primary", on_click=navigate, args=(RISK,))
        st.button("Take the fraud quiz", on_click=navigate, args=(QUIZ,))

    summary = get_home_summary()
    if summary is None:
        return
    try:
        model_count = len(json.loads((ROOT / "results.json").read_text(encoding="utf-8"))["metrics"])
    except (OSError, ValueError, KeyError, TypeError):
        results = get_evaluation()
        model_count = len(results["metrics"]) if results is not None else "Unavailable"
    st.subheader("Research overview")
    kpis = (
        ("Total respondents", summary["respondents"], "Complete questionnaires in the original study."),
        ("Survey questions", summary["questions"], "Questionnaire fields, excluding the timestamp."),
        ("Mean cognitive awareness", f"{summary['mean_cognitive']:.2f}/{len(SCENARIOS)}",
         "Average number of correct scenario answers per respondent."),
        ("Fraud scenarios", len(SCENARIOS), "The five scored questions in the research quiz."),
        ("Evaluated ML models", model_count, "Classifiers evaluated on the same holdout split."),
    )
    with st.container(key="home_kpis"):
        for column, (label, value, help_text) in zip(st.columns(len(kpis)), kpis, strict=True):
            column.metric(label, value, help=help_text, border=True)

    first, second = st.columns(2)
    counts = summary["scenario_correct"]
    lowest = min(counts.values())
    with first:
        with st.container(border=True):
            st.subheader("Scam recognition")
            weakest = ", ".join(name for name, count in counts.items() if count == lowest)
            st.write(f"**{weakest}** had the lowest recognition, with "
                     f"**{lowest} of {summary['respondents']}** correct answers.")
            st.button("Explore research charts", on_click=navigate, args=(RESEARCH,))
    with second:
        with st.container(border=True):
            st.subheader("Survey-based vulnerability")
            st.write(f"The study’s CVI rule classified **{summary['high_risk']} of {summary['respondents']}** "
                     "respondents as High Risk.")
            st.button("Explore model performance", on_click=navigate, args=(PERFORMANCE,))


@st.cache_data
def build_project_archive(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for filename, file_revision in files:
            if file_revision is not None:
                archive.write(ROOT / filename, arcname=filename)
    return buffer.getvalue()


def render_downloads():
    st.subheader("Project downloads")
    st.caption("The ZIP includes source code, model and available research artifacts. "
               "Participant-level survey responses are excluded.")
    try:
        files = tuple((filename, revision(ROOT / filename)) for filename in PROJECT_FILES)
        bundle = build_project_archive(files)
        st.download_button("Project files (ZIP)", bundle, "SCAM_Shield_Project.zip",
                           "application/zip", on_click="ignore", key="download_project")
    except OSError:
        st.info("The project archive is temporarily unavailable.")
    for label, filename, mime in DOWNLOADS:
        try:
            data = (ROOT / filename).read_bytes()
        except OSError:
            st.caption(f"{label} is unavailable.")
        else:
            st.download_button(label, data, filename, mime, on_click="ignore", key=f"download_{filename}")


def render_about():
    st.title("About Project and Downloads")
    st.subheader("SCAM-Shield")
    st.write(f"**{TITLE}**")
    st.caption(f"{AUTHOR} · {PROGRAM} · {COLLEGE}")
    st.subheader("Research objectives")
    st.markdown(
        "- Measure student recognition of five common payment and impersonation scams.\n"
        "- Quantify the contribution of reported habits and the confidence gap to the CVI.\n"
        "- Compare Logistic Regression, Decision Tree and Random Forest against the CVI labels."
    )
    st.subheader("Methodology and system architecture")
    for title, description in (
        ("Survey preparation", "Normalize questionnaire responses and validate complete rows before analysis."),
        ("Rule-based scoring", "Use five scenario answers, reported habits and confidence to calculate the CVI and risk label."),
        ("Model evaluation", f"Fit a one-hot encoder and three classifiers on the training partition using the {len(FEATURES)} "
         "profile and habit features. Evaluate all models on the same stratified holdout."),
        ("Streamlit dashboard", "Run the fitted Random Forest on submitted profile answers, calculate CVI after the quiz, "
         "and show recommendations and aggregate survey charts."),
    ):
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(description)
    st.subheader("Research limitations")
    st.write("The study uses a small local sample, self-reported habits and a five-item quiz. The CVI is based on scoring "
             "rules chosen for the project. Model performance measures how well the classifiers match those labels. "
             "The study did not track verified fraud outcomes.")
    st.subheader("Future scope")
    st.write("Recruit students across multiple colleges, expand the scenario set, and validate the score against "
             "independently documented outcomes before assessing whether it predicts future incidents.")
    render_downloads()


def main():
    configure()
    pages = {
        HOME: render_home,
        RISK: render_risk,
        QUIZ: render_quiz,
        RESEARCH: render_analytics,
        PERFORMANCE: render_performance,
        RECOMMENDATIONS: render_recommendations,
        ABOUT: render_about,
    }
    with st.sidebar:
        st.markdown(BRAND, unsafe_allow_html=True)
        st.caption("Student cybersecurity research")
        page = st.radio("Navigation", list(pages), key="section", label_visibility="collapsed")
    pages[page]()


if __name__ == "__main__":
    main()
