"""Score the survey, evaluate classifiers, and generate the submission figures."""
import argparse
import json
import pickle
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parent
FEATURES = ["Age group", "Stream", "Level of study", "Daily UPI transactions",
            "Confidence level", "Public Wi-Fi usage", "Third-party APK installation",
            "URL check frequency", "PIN reuse"]
SCENARIOS = ["QR payment", "SBI domain", "Fake credit SMS", "Fake utility APK", "Digital arrest"]
KEYS = ["deducted", "sbi.bank.in", "check actual", "never ask", "never conducts"]
WEIGHTS = {
    FEATURES[5]: {"frequently": 2, "sometimes": 1},
    FEATURES[6]: {"yes": 3},
    FEATURES[7]: {"rarely / never": 2, "sometimes": 1},
    FEATURES[8]: {"yes, for most apps": 2, "only for non-important apps": 1},
}
LOSS = ["Lost money", "Almost lost", "Never"]
LOSS_LOOKUP = {"yes, lost money": LOSS[0], "almost (stopped at the last moment)": LOSS[1],
               "never": LOSS[2]}
RISK_THRESHOLD = 6
CHARTS = ["chart1_scenarios.png", "chart2_victimization.png", "chart3_ml_comparison.png"]


def scenario_correct(index, answer):
    return KEYS[index] in answer.casefold()


def score_values(profile, answers):
    cognitive = sum(scenario_correct(index, answer)
                    for index, answer in zip(range(len(KEYS)), answers, strict=True))
    behavior = behavior_score(profile)
    penalty = 2 * int("very confident" in profile[FEATURES[4]].casefold() and cognitive <= 3)
    cvi = 2 * (5 - cognitive) + behavior + penalty
    return dict(C_score=cognitive, B_score=behavior, O_gap=penalty, CVI=cvi,
                Risk=int(cvi >= RISK_THRESHOLD))


def behavior_score(profile):
    return sum(weights.get(profile[field].strip().casefold(), 0)
               for field, weights in WEIGHTS.items())


def read_survey(path):
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    if raw.shape[1] != 16:
        raise ValueError("Expected timestamp plus 15 survey columns in questionnaire order.")
    survey = raw.iloc[:, 1:].apply(lambda col: col.str.replace(r"\s+", " ", regex=True).str.strip())
    survey = survey.loc[~survey.eq("").all(axis=1)].reset_index(drop=True)
    if survey.eq("").any().any():
        raise ValueError("Incomplete response found. Supply complete questionnaire rows.")
    survey.columns = FEATURES + ["Victimization"] + SCENARIOS
    return survey, [str(raw.columns[i]).strip() for i in range(11, 16)]


def train(csv_path, *, detailed=False):
    survey, questions = read_survey(csv_path)
    x = survey[FEATURES]
    scores = pd.DataFrame(
        [score_values(row, [row[name] for name in SCENARIOS]) for row in survey.to_dict("records")]
    )
    y = scores["Risk"]
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.30, stratify=y, random_state=42)
    estimators = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Decision Tree": DecisionTreeClassifier(random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42),
    }
    metrics = {}
    for name, estimator in estimators.items():
        pipeline = make_pipeline(OneHotEncoder(handle_unknown="ignore"), estimator)
        pipeline.fit(x_train, y_train)
        predicted = pipeline.predict(x_test)
        metrics[name] = {"Accuracy": accuracy_score(y_test, predicted),
                         "F1-Score": f1_score(y_test, predicted, pos_label=1, zero_division=0)}
        if detailed:
            metrics[name].update({
                "Precision": precision_score(y_test, predicted, pos_label=1, zero_division=0),
                "Recall": recall_score(y_test, predicted, pos_label=1, zero_division=0),
                "Confusion matrix": confusion_matrix(y_test, predicted, labels=[0, 1]).tolist(),
            })
        if name == "Random Forest":
            forest = pipeline

    loss = survey["Victimization"].str.casefold().map(LOSS_LOOKUP)
    if loss.isna().any():
        raise ValueError("Unrecognized victimization response.")
    results = {
        "responses": len(survey), "train": len(x_train), "test": len(x_test),
        "high_risk": int(y.sum()), "test_high_risk": int(y_test.sum()),
        "very_confident": int(survey[FEATURES[4]].str.contains("very confident", case=False).sum()),
        "penalized": int(scores.O_gap.gt(0).sum()), "metrics": metrics,
        "scenarios": {name: int(survey[name].str.contains(key, case=False, regex=False).sum())
                      for name, key in zip(SCENARIOS, KEYS, strict=True)},
        "loss": {name: int(loss.eq(name).sum()) for name in LOSS},
    }
    options = {name: sorted(survey[name].unique().tolist()) for name in FEATURES + SCENARIOS}
    if "Frequently" not in options[FEATURES[5]]:
        options[FEATURES[5]].append("Frequently")
    artifact = {"pipeline": forest, "options": options, "questions": questions,
                "training_options": {name: x_train[name].unique().tolist() for name in FEATURES}}
    return artifact, results


def save_charts(results, output):
    sns.set_theme(style="whitegrid", rc={"axes.spines.top": False, "axes.spines.right": False,
                                         "text.color": "#142640", "axes.labelcolor": "#142640"})
    n = results["responses"]
    teal, blue, gold = "#087F83", "#244A79", "#E8AF53"

    def save(fig, index):
        fig.savefig(output / CHARTS[index], dpi=300, facecolor="white")
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.2), layout="constrained")
    values = list(results["scenarios"].values())
    bars = ax.barh(SCENARIOS, [100 * value / n for value in values], color=teal)
    ax.bar_label(bars, labels=[f"{100 * v / n:.1f}%  ({v}/{n})" for v in values], padding=5)
    ax.invert_yaxis()
    ax.set(xlim=(0, 109), xticks=range(0, 101, 20), xlabel="Correct responses (%)",
           title="Accuracy by scam scenario")
    ax.grid(axis="y", visible=False)
    save(fig, 0)

    fig, ax = plt.subplots(figsize=(7, 4.2), layout="constrained")
    counts = list(results["loss"].values())
    wedges, _, _ = ax.pie(counts, startangle=95, colors=[blue, gold, "#8BD2CB"],
                          autopct=lambda percent: f"{percent:.1f}%" if percent else "",
                          pctdistance=0.68, wedgeprops={"edgecolor": "white", "linewidth": 2},
                          textprops={"color": "#142640", "bbox": {"facecolor": "white", "edgecolor": "none",
                                                                  "boxstyle": "round,pad=.25"}})
    ax.legend(wedges, [f"{name} ({count})" for name, count in zip(LOSS, counts, strict=True)],
              loc="center left", bbox_to_anchor=(0.92, 0.5), frameon=False)
    ax.set_title("Reported scam experience\nRespondent or close family")
    save(fig, 1)

    fig, ax = plt.subplots(figsize=(8, 4.15), layout="constrained")
    positions = np.arange(len(results["metrics"]))
    for shift, metric, color in [(-0.18, "Accuracy", blue), (0.18, "F1-Score", teal)]:
        bars = ax.bar(positions + shift, [100 * m[metric] for m in results["metrics"].values()],
                     width=0.34, color=color, label=metric)
        ax.bar_label(bars, fmt="%.1f%%", padding=3)
    ax.set(xticks=positions, xticklabels=list(results["metrics"]), ylim=(0, 119),
           yticks=range(0, 101, 20), ylabel="Score (%)",
           title=f"Model comparison on {results['test']} held-out responses")
    ax.legend(loc="upper center", ncol=2, frameon=False)
    ax.grid(axis="x", visible=False)
    save(fig, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=ROOT / "survey.csv")
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    artifact, results = train(args.csv)
    save_charts(results, args.output)
    with (args.output / "scam_shield_model.pkl").open("wb") as handle:
        pickle.dump(artifact, handle)
    data = json.dumps(results, indent=2)
    (args.output / "results.json").write_text(data + "\n", encoding="utf-8")
    print(data)


if __name__ == "__main__":
    main()
