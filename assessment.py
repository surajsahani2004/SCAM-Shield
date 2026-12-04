"""Session-local profile prediction, quiz and CVI feedback."""
import pickle
import re
from itertools import batched

import pandas as pd
import streamlit as st

from dashboard_ui import AMBER, horizontal_bars, probability_gauge, show_chart
from train_and_visualize import (
    FEATURES, RISK_THRESHOLD, ROOT, SCENARIOS, WEIGHTS, behavior_score, scenario_correct,
    score_values, train,
)

SCENARIO_GUIDANCE = (
    ("QR code fraud", "To receive a UPI payment, share your UPI ID or your own receiving QR. "
     "If someone asks you to scan their QR and enter your PIN to receive money, stop the transaction."),
    ("KYC phishing", "Open the bank app or use a saved official website to check for KYC requests. "
     "Verify the full domain and keep OTPs and banking credentials private."),
    ("Fake payment messages", "Check the balance and transaction history in your own bank or UPI app. "
     "If a caller claims a mistaken transfer, verify the credit and contact the provider before sending money."),
    ("Malicious APKs", "Verify utility bills in the provider’s official app or website. "
     "Install apps from trusted stores and avoid APK attachments from chats or texts."),
    ("Digital arrest scams", "End the call and verify the claim using a police contact you find independently. "
     "Treat requests to transfer money to a verification account as a fraud warning."),
)

HABIT_GUIDANCE = (
    ("Public Wi-Fi", "Use mobile data or a trusted connection for UPI and banking."),
    SCENARIO_GUIDANCE[3],
    SCENARIO_GUIDANCE[1],
    ("PIN and password reuse", "Use a unique password for each account and keep your UPI PIN private."),
)


@st.cache_resource
def load_artifact(model_revision, survey_revision):
    model_path = ROOT / "scam_shield_model.pkl"
    if model_revision is not None:
        with model_path.open("rb") as handle:
            return pickle.load(handle)
    return train(ROOT / "survey.csv")[0]


def revision(path):
    return (path.stat().st_mtime_ns, path.stat().st_size) if path.is_file() else None


def get_artifact():
    try:
        artifact = load_artifact(revision(ROOT / "scam_shield_model.pkl"), revision(ROOT / "survey.csv"))
        if (len(artifact["questions"]) != len(SCENARIOS)
                or not all(artifact["options"].get(name) for name in FEATURES + SCENARIOS)):
            raise ValueError("Incomplete model artifact.")
        return artifact
    except (OSError, ValueError, KeyError, TypeError, ImportError, EOFError, AttributeError, pickle.UnpicklingError):
        st.error("The model could not be loaded. Restore the project model or regenerate it from the survey.")
        return None


def risk_label(risk):
    return "High Risk" if risk else "Low Risk"


def remember_profile(field, key):
    draft = st.session_state.get("profile_draft", {})
    st.session_state.profile_draft = {**draft, field: st.session_state[key]}


def reset_profile():
    for name in ("profile_draft", "submitted_profile", "prediction"):
        st.session_state.pop(name, None)
    for index in range(len(FEATURES)):
        st.session_state.pop(f"profile_field_{index}", None)


def profile_fields(artifact, fields):
    profile = {}
    for row in batched(fields, 2):
        for index, column in zip(row, st.columns(2)):
            field = FEATURES[index]
            options = artifact["options"][field]
            key = f"profile_field_{index}"
            previous = st.session_state.get("profile_draft", {}).get(field)
            with column:
                profile[field] = st.selectbox(
                    field, options, index=options.index(previous) if previous in options else None,
                    placeholder="Select an answer", key=key, on_change=remember_profile, args=(field, key),
                )
    return profile


def predict_profile(artifact, profile):
    pipeline = artifact["pipeline"]
    frame = pd.DataFrame([profile], columns=FEATURES)
    risk = int(pipeline.predict(frame)[0])
    probability = float(pipeline.predict_proba(frame)[0, list(pipeline.classes_).index(1)])
    unseen = [field for field in FEATURES if profile[field] not in artifact["training_options"][field]]
    return risk, probability, unseen


def render_risk():
    st.title("Cyber Risk Assessment")
    st.caption("Choose a response for each field, then run the Random Forest assessment.")
    artifact = get_artifact()
    if artifact is None:
        return

    with st.container(border=True):
        st.subheader("Student profile")
        profile = profile_fields(artifact, range(5))
        st.subheader("Payment and security habits")
        profile.update(profile_fields(artifact, range(5, len(FEATURES))))
        with st.container(horizontal=True):
            assess = st.button("Run assessment", type="primary")
            st.button("Reset profile", on_click=reset_profile)

    if assess:
        if any(value is None for value in profile.values()):
            st.warning("Select an answer for all nine fields before running the assessment.")
        else:
            try:
                prediction = predict_profile(artifact, profile)
            except (KeyError, ValueError, AttributeError, IndexError):
                st.error("The model could not evaluate this profile. Check that the fitted pipeline matches the project.")
            else:
                st.session_state.submitted_profile = profile
                st.session_state.prediction = prediction

    if "prediction" in st.session_state:
        if profile != st.session_state.submitted_profile:
            st.info("The results below use your last submitted profile. Run the assessment to apply your edits.")
        risk, probability, unseen = st.session_state.prediction
        with st.container(border=True):
            st.subheader("Random Forest prediction")
            (st.warning if risk else st.success)(f"Predicted classification · {risk_label(risk)}")
            st.write("Estimated probability of the CVI-defined High Risk class")
            probability_gauge(probability)
            if unseen:
                st.warning(f"Selected categories absent from training data: {', '.join(unseen)}. "
                           "The encoder ignores those categories, which still count under the CVI rules.")
    st.caption("The model estimates a survey-derived classification. Its probability is uncalibrated, "
               "and it does not predict verified future fraud outcomes.")
    render_cvi()


def remember_answer(index, key):
    answers = st.session_state.get("quiz_answers", {})
    st.session_state.quiz_answers = {**answers, index: st.session_state[key]}


def advance_quiz(step):
    st.session_state.quiz_index += step


def restart_quiz():
    for name in ("quiz_index", "quiz_answers", "submitted_quiz"):
        st.session_state.pop(name, None)
    for index in range(len(SCENARIOS)):
        st.session_state.pop(f"scenario_{index}", None)


def render_quiz():
    st.title("Interactive Fraud Quiz")
    st.caption("Answer the five survey scenarios to see how many scams you recognised and review each answer.")
    artifact = get_artifact()
    if artifact is None:
        return
    if "submitted_quiz" in st.session_state:
        render_quiz_review(artifact, st.session_state.submitted_quiz)
        return

    index = st.session_state.setdefault("quiz_index", 0)
    answers = st.session_state.get("quiz_answers", {})
    total = len(SCENARIOS)
    st.progress(len(answers) / total, text=f"{len(answers)} of {total} answered")
    with st.container(border=True):
        st.caption(f"Question {index + 1} of {total}")
        st.subheader(SCENARIO_GUIDANCE[index][0])
        question = re.sub(r"^Scenario\s+\d+\s*:\s*", "", artifact["questions"][index])
        options = artifact["options"][SCENARIOS[index]]
        previous = answers.get(index)
        key = f"scenario_{index}"
        selected = st.radio(question, options, index=options.index(previous) if previous in options else None,
                            key=key, on_change=remember_answer, args=(index, key))
        with st.container(horizontal=True):
            st.button("Back", disabled=index == 0, on_click=advance_quiz, args=(-1,))
            if index < total - 1:
                st.button("Next question", type="primary", disabled=selected is None,
                          on_click=advance_quiz, args=(1,))
            elif st.button("Submit quiz", type="primary", disabled=len(answers) != total):
                st.session_state.submitted_quiz = tuple(answers[item] for item in range(total))
                st.rerun()
            if answers:
                st.button("Restart quiz", on_click=restart_quiz)


def render_quiz_review(artifact, answers):
    correct = [scenario_correct(index, answer) for index, answer in enumerate(answers)]
    st.progress(1.0, text=f"{len(answers)} of {len(SCENARIOS)} answered")
    st.metric("Cognitive awareness score", f"{sum(correct)}/{len(SCENARIOS)}", border=True)
    st.button("Restart quiz", on_click=restart_quiz)
    st.subheader("Answer review")
    for index, (name, explanation) in enumerate(SCENARIO_GUIDANCE):
        status = "Correct" if correct[index] else "Needs review"
        with st.expander(f"{name} · {status}", expanded=not correct[index]):
            st.text(f"Your answer: {answers[index]}")
            valid = [answer for answer in artifact["options"][SCENARIOS[index]] if scenario_correct(index, answer)]
            st.text(f"Correct answer: {' / '.join(valid)}")
            st.write(explanation)
    render_cvi()


def render_cvi():
    st.subheader("Calculated Cyber Vulnerability Index")
    profile = st.session_state.get("submitted_profile")
    answers = st.session_state.get("submitted_quiz")
    if profile is None or answers is None:
        if profile is not None:
            st.metric("Behavioral risk score", behavior_score(profile), border=True)
        st.info("Submit your profile in Cyber Risk Assessment and finish the Fraud Quiz to calculate your CVI.")
        return

    scores = score_values(profile, answers)
    cognitive, habits, penalty, cvi = (scores[field] for field in ("C_score", "B_score", "O_gap", "CVI"))
    awareness_points = 2 * (len(SCENARIOS) - cognitive)
    with st.container(border=True):
        (st.warning if scores["Risk"] else st.success)(f"Calculated classification · {risk_label(scores['Risk'])}")
        first, second = st.columns(2)
        first.metric("Cognitive awareness", f"{cognitive}/{len(SCENARIOS)}", border=True)
        first.metric("Overconfidence penalty", penalty, border=True)
        second.metric("Behavioral risk score", habits, border=True)
        second.metric("Final CVI", cvi, border=True)
        st.latex(r"\mathrm{CVI} = 2 \times (5-C_{\mathrm{score}}) + B_{\mathrm{score}} + O_{\mathrm{gap}}")
        st.write(f"**1. Scenario contribution** · 2 × (5 − {cognitive}) = {awareness_points}")
        st.write(f"**2. Add behavioral points** · {awareness_points} + {habits} = {awareness_points + habits}")
        st.write(f"**3. Add confidence penalty** · {awareness_points + habits} + {penalty} = **{cvi}**")
        st.caption(f"High Risk begins at a CVI of {RISK_THRESHOLD}. "
                   "The confidence rule adds two points for a Very Confident response with at most three correct answers.")
        labels = ["Missed scenarios", "Behavioral points", "Confidence penalty"]
        figure = horizontal_bars(labels, [awareness_points, habits, penalty], color=AMBER, axis="CVI contribution")
        show_chart(figure, "cvi_components", "Points each component contributes to the calculated CVI.", height=235)
        prediction = st.session_state.get("prediction")
        if prediction and prediction[0] != scores["Risk"]:
            st.info("The two classifications differ. The Random Forest uses the profile and habits. "
                    "The calculated CVI also uses your quiz answers.")


def render_recommendations():
    st.title("Security Recommendations")
    profile = st.session_state.get("submitted_profile")
    answers = st.session_state.get("submitted_quiz")
    priorities = {}
    if profile:
        for (field, weights), (title, guidance) in zip(WEIGHTS.items(), HABIT_GUIDANCE, strict=True):
            if weights.get(profile[field].strip().casefold(), 0):
                priorities[title] = (guidance, "Based on a reported habit")
    if answers:
        for index, (title, guidance) in enumerate(SCENARIO_GUIDANCE):
            if not scenario_correct(index, answers[index]):
                reason = "Based on a missed quiz scenario"
                if title in priorities:
                    reason = "Based on a reported habit and a missed quiz scenario"
                priorities[title] = (guidance, reason)
    if profile and answers and score_values(profile, answers)["O_gap"]:
        priorities["Verify urgent requests"] = (
            "Pause when a caller or message creates urgency. Verify the request using official contact details.",
            "Based on the confidence-gap rule",
        )
    if priorities:
        st.subheader("Your priorities")
        for title, (guidance, reason) in priorities.items():
            recommendation_card(title, guidance, reason)
    elif profile or answers:
        st.info("Your submitted answers have no matching priority items. Use the guides below to review common scams.")
    else:
        st.info("Submit a profile or quiz to see personalized guidance.")

    st.subheader("Scam prevention guides")
    for title, guidance in SCENARIO_GUIDANCE:
        if title not in priorities:
            recommendation_card(title, guidance)

    st.subheader("Official Indian resources")
    st.write("For financial cyber fraud, call **1930** promptly and report the incident through the national portal.")
    st.link_button("National Cyber Crime Reporting Portal", "https://cybercrime.gov.in/")
    st.link_button("RBI fraud awareness guide", "https://rbi.org.in/commonman/Upload/english/Content/PDFs/English%20BEAWARE.pdf")
    st.link_button("CERT-In online scams advisory",
                   "https://www.cert-in.org.in/s2cMainServlet?VLCODE=CIAD-2024-0050&pageid=PUBVLNOTES02")


def recommendation_card(title, guidance, reason=None):
    with st.container(border=True):
        st.markdown(f"**{title}**")
        if reason:
            st.caption(reason)
        st.write(guidance)
