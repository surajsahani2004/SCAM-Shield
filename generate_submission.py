"""Generate the research report, presentation and architecture diagram."""
import json

from docx import Document
from docx.shared import Inches as DI, Pt as DP, RGBColor as DC, Mm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

from train_and_visualize import CHARTS, ROOT

TITLE = ("SCAM-Shield: A Hybrid Behavioral and Cognitive Machine Learning Framework for "
         "Predicting UPI and Phishing Vulnerability Among College Students in Mumbai")
AUTHOR = "Suraj Sahani"
COLLEGE = "Kirti M. Doongursee College, Mumbai"
PROGRAM = "M.Sc. Computer Science (Part-1)"
FORMULA = "CVI = 2 × (5 − C_score) + B_score + O_gap"
NAVY, TEAL, WHITE, PALE, MUTED = "142640", "087F83", "FFFFFF", "EDF5F6", "416078"
ARCHITECTURE = ROOT / "docs" / "system_architecture.png"
SCREENSHOTS = (
    ("home", "Home Dashboard", "Five research indicators and entry points to the assessment and quiz."),
    ("risk_assessment", "Cyber Risk Assessment", "Random Forest class and probability for an illustrative profile."),
    ("fraud_quiz", "Interactive Fraud Quiz", "The question counter and completion indicator guide the five-item quiz."),
    ("quiz_review", "Fraud Quiz Review", "Submitted answers receive per-scenario feedback and a cognitive score."),
    ("cvi_breakdown", "Calculated CVI", "The component scores explain how the example reaches a CVI of 15."),
    ("research_profile", "Research Analytics — Student Profile", "Aggregate profile charts and subgroup controls in the restricted copy."),
    ("research_habits", "Research Analytics — Payment Habits", "Aggregate distributions for UPI use and security habits."),
    ("research_fraud_experience", "Research Analytics — Fraud Experience", "Prior fraud experience for the respondent or close family."),
    ("research_awareness", "Research Analytics — Awareness and Vulnerability", "Scenario recognition and the cognitive, confidence and CVI distributions."),
    ("model_performance", "Machine Learning Performance", "Four evaluation measures for each classifier on the original holdout."),
    ("model_confusion_matrix", "Machine Learning — Confusion Matrix", "Actual CVI classes, predicted classes and partition counts."),
    ("recommendations", "Security Recommendations", "Priorities based on the demonstration responses and official resources."),
    ("about_downloads", "About Project and Downloads", "Research material, source and the shareable project bundle."),
)
METRICS = ("Accuracy", "Precision", "Recall", "F1-Score")


def pct(number):
    return f"{number:.1%}"


def metric_rows(results):
    return [["Model", "Accuracy", "Precision", "Recall", "F1-score"]] + [
        [name, *(pct(values[metric]) for metric in METRICS)]
        for name, values in results["metrics"].items()
    ]


def confusion_rows(results):
    rows = [["Model", "TN", "FP", "FN", "TP"]]
    for name, values in results["metrics"].items():
        counts = [str(count) for row in values["Confusion matrix"] for count in row]
        rows.append([name, *counts])
    return rows


def architecture_diagram():
    from matplotlib import pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    navy, teal, muted = f"#{NAVY}", f"#{TEAL}", f"#{MUTED}"
    figure, axis = plt.subplots(figsize=(12, 6.2), dpi=240)
    axis.set(xlim=(0, 12), ylim=(0, 6.2))
    axis.set_axis_off()
    figure.subplots_adjust(left=0, bottom=0, right=1, top=1)

    def box(x, y, title, lines, *, public=False):
        axis.add_patch(FancyBboxPatch(
            (x, y), 3.25, 1.14, boxstyle="round,pad=0.04,rounding_size=0.10",
            ec="#9FCAC9" if public else "#B6CADC", fc="#EDF5F6" if public else "#F2F6FB", lw=1.2,
        ))
        axis.text(x+.18, y+.88, title, color=teal, fontweight="bold", fontsize=11, va="top")
        axis.text(x+.18, y+.58, lines, color=navy, fontsize=9, va="top", linespacing=1.35)

    def arrow(start, end):
        axis.annotate("", xy=end, xytext=start, arrowprops={"arrowstyle": "-|>", "color": teal, "lw": 1.5})

    axis.text(.45, 5.84, "SCAM-Shield system architecture", color=navy, fontsize=20, fontweight="bold")
    axis.text(.45, 5.40, "Restricted research workflow", color=muted, fontsize=11, fontweight="bold")
    axis.text(.45, 3.43, "Streamlit assessment and shared research views", color=muted,
              fontsize=11, fontweight="bold")
    box(.45, 3.92, "Private survey", "Validate 15 survey items and\nretain questionnaire order.")
    box(4.38, 3.92, "Scoring and evaluation", "Derive CVI labels, then fit and evaluate\nthree models on the original split.")
    box(8.30, 3.92, "Shareable research outputs", "Export cohort totals and evaluation counts.\nRetain the fitted Random Forest pipeline.", public=True)
    box(.45, 1.85, "Submitted profile and quiz", "Store responses in the current session.\nRun each assessment on submission.", public=True)
    box(4.38, 1.85, "Prediction and feedback", "Predict from profile and habits.\nCalculate CVI with the quiz and show tips.", public=True)
    box(8.30, 1.85, "Research and downloads", "Render aggregate charts, model metrics\nand all shareable project files.", public=True)
    arrow((3.79, 4.49), (4.30, 4.49))
    arrow((7.72, 4.49), (8.22, 4.49))
    arrow((3.79, 2.43), (4.30, 2.43))
    arrow((9.92, 3.86), (9.92, 3.06))
    axis.annotate("", xy=(7.15, 3.06), xytext=(8.62, 3.86),
                  arrowprops={"arrowstyle": "-|>", "color": teal, "lw": 1.5})
    axis.text(.45, .97, "Restricted copy", color=teal, fontweight="bold", fontsize=10)
    axis.text(2.40, .97, "Optional private survey enables subgroup filters and reproduction of the original evaluation.",
              color=navy, fontsize=9)
    axis.text(.45, .55, "Shared copy", color=teal, fontweight="bold", fontsize=10)
    axis.text(2.40, .55, "The ZIP contains the trained pipeline, full-cohort aggregates and documentation.",
              color=navy, fontsize=9)
    ARCHITECTURE.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(ARCHITECTURE, facecolor="white")
    plt.close(figure)


def word_table(doc, rows):
    table = doc.add_table(rows=0, cols=len(rows[0]))
    table.style = "Light Shading Accent 1"
    for index, values in enumerate(rows):
        cells = table.add_row().cells
        for cell, value in zip(cells, values, strict=True):
            cell.text = value
        properties = cells[0]._tc.getparent().get_or_add_trPr()
        properties.append(OxmlElement("w:cantSplit"))
        if index == 0:
            properties.append(OxmlElement("w:tblHeader"))
    return table


def figure(doc, index, caption, width=5.65):
    doc_image(doc, ROOT / CHARTS[index], caption, width)


def doc_image(doc, path, caption, width=5.65):
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=DI(width))
    doc.add_paragraph(caption, style="Caption")


def report(r, summary):
    doc = Document()
    doc.core_properties.title = TITLE
    doc.core_properties.author = AUTHOR
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin, sec.bottom_margin = Mm(19), Mm(19)
    sec.left_margin, sec.right_margin = Mm(24), Mm(24)
    for name, size, color in [("Normal", 11, NAVY), ("Heading 1", 17, TEAL),
                              ("Title", 28, NAVY), ("Caption", 9, MUTED)]:
        font = doc.styles[name].font
        font.name, font.size, font.color.rgb = "Calibri", DP(size), DC.from_string(color)
    header = sec.header.paragraphs[0]
    header.add_run("SCAM-SHIELD  /  M.SC. COMPUTER SCIENCE").bold = True
    footer = sec.footer.paragraphs[0]
    footer.add_run(f"{AUTHOR}  /  Individual research submission").italic = True
    footer.add_run("    •    ")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)

    def heading(number, name, new_page=False):
        paragraph = doc.add_heading(f"{number}. {name}", level=1)
        if new_page:
            paragraph.paragraph_format.page_break_before = True

    def body(text):
        doc.add_paragraph(text)

    heading(1, "Research Title")
    doc.add_paragraph(TITLE, style="Title")
    body(f"{AUTHOR}  |  Single researcher / individual submission")
    body(f"{PROGRAM}\n{COLLEGE}")
    heading(2, "Introduction")
    body("Unified Payments Interface (UPI) lets students send and receive money through mobile apps. "
         "Scammers can exploit routine payment interactions through misleading QR requests, fake bank links, "
         "false credit alerts, malicious app downloads and impersonation. This study examines how scenario "
         "knowledge, self-reported habits and confidence contribute to a survey-based vulnerability score.")
    heading(3, "Problem Statement")
    body("Self-reported confidence can conceal weaknesses in specific fraud scenarios. A student may also "
         "recognize a scam in a quiz while reporting habits that increase exposure. The study asks how a "
         "combined score can capture these two dimensions and how closely models using profile and behavior "
         "responses can reproduce its high-risk label.")
    heading(4, "Research Objectives")
    for target in ["Measure recognition across five UPI and phishing scenarios.",
                   "Quantify risky habits and flag high confidence paired with limited scenario accuracy.",
                   "Compare Logistic Regression, Decision Tree and Random Forest on a common holdout.",
                   "Provide personalized feedback through an interactive Streamlit prototype."]:
        doc.add_paragraph(target, style="List Bullet")
    heading(5, "Scope of Research")
    body(f"The analysis covers {r['responses']} questionnaire responses for a Mumbai college-student research "
         "project. It uses self-reported habits and a five-item scenario quiz. The survey asks about prior scam "
         "experience for the respondent or a close family member. Geographic generalization and prediction of "
         "future fraud require a larger sample and independently observed outcomes.")
    body("The public demonstrator includes full-cohort distributions. Authorized researchers can add the "
         "private survey for subgroup analysis and to reproduce the evaluation.")

    heading(6, "Research Gap", new_page=True)
    body("For this project, the measurement gap is how to represent a mismatch between stated confidence and "
         "demonstrated scenario recognition. SCAM-Shield operationalizes this gap as a two-point penalty "
         "when a very confident respondent answers at most three items correctly. The penalty is a design "
         "choice. The study does not estimate its relationship with subsequent financial loss.")
    heading(7, "Methodology")
    body("Whitespace was normalized, blank rows were excluded, and complete responses were required. "
         f"All {r['responses']} supplied responses entered the analysis. Indices below are zero-based. "
         "The timestamp was excluded from scoring and model features.")
    word_table(doc, [
        ["Component", "Survey scoring rule"],
        ["C_score (0–5)", "Award one point per case-insensitive substring match in columns 11–15: "
         "deducted, sbi.bank.in, check actual, never ask, never conducts."],
        ["B_score (0–9)", "APK Yes +3. Public Wi-Fi Frequently +2, Sometimes +1. URL checking Rarely / Never "
         "+2, Sometimes +1. PIN reuse for most apps +2, only for non-important apps +1. Other responses add zero."],
        ["O_gap (0 or 2)", "Add 2 when confidence contains “Very Confident” and C_score ≤ 3."],
        ["Risk label", f"{FORMULA}. High Risk (1) if CVI ≥ 6, otherwise Low Risk (0)."],
    ])
    body(f"The 70/30 stratified split (random_state=42) produced {r['train']} training and {r['test']} test "
         f"responses. One-hot encoding was fitted on the training partition for each model. All models used "
         "columns 1–9 (age, stream, level of study, daily UPI frequency, confidence and four habits). "
         "The five scenario answers and victimization response were excluded from model inputs. "
         "A 100-tree Random Forest was serialized with its fitted encoder for the app.")
    body("Accuracy is the share of all test cases classified correctly. F1 is the harmonic mean of precision "
         "and recall for High Risk (1). No holdout-driven hyperparameter tuning was performed.")

    heading(8, "System Architecture", new_page=True)
    doc_image(doc, ARCHITECTURE, "System architecture. The model and aggregate results connect the research workflow to the dashboard.", 6.30)
    word_table(doc, [
        ["Stage", "Input → Processing → Output"],
        ["Preparation", "Survey CSV → normalize text and validate complete rows → analysis data"],
        ["Rule-based scoring", "Quiz answers, confidence and habits → C_score, B_score, O_gap → CVI and Risk"],
        ["Model evaluation", "Profile and habits + Risk label → stratified holdout and training-only encoding "
         "→ three classifier evaluations and a saved Random Forest pipeline"],
        ["Profile assessment", "Nine submitted fields → saved pipeline → classification and interactive "
         "High Risk probability gauge. The dashboard flags input categories absent from training."],
        ["Quiz and feedback", "Five scenarios with progress and answer review → cognitive score. The submitted "
         "profile and quiz produce the CVI breakdown and tailored security recommendations."],
        ["Research views", "Fourteen Plotly charts show whole-cohort distributions or filtered aggregates "
         "in the restricted copy. The evaluation page compares metrics, confusion matrices and data partitions."],
        ["Project downloads", "The project ZIP includes the model, aggregate results, source and research materials. "
         "The original participant-level survey is maintained separately."],
    ])
    heading(9, "Tools and Technologies", new_page=True)
    body("Python 3.12 and pandas handle validation and scoring. scikit-learn provides one-hot encoding, "
         "stratified splitting, classifiers and metrics. The dark, responsive Streamlit interface uses Plotly for "
         "interactive charts. Streamlit session state keeps profile and quiz submissions available while the user "
         "navigates. Each flow can be reset independently. Matplotlib and seaborn produce the original research "
         "figures, and python-docx and python-pptx generate the submission documents.")
    word_table(doc, [
        ["Location", "Role"],
        ["app.py, assessment.py, dashboard_ui.py", "Navigation, session-local assessment, downloads and interface components."],
        ["research_dashboard.py, research_summary.json", "Aggregate research views and the shareable snapshot."],
        ["train_and_visualize.py, results.json, scam_shield_model.pkl", "Original scoring, evaluation summary and fitted pipeline."],
        ["generate_submission.py, docs/", "Office document generation, architecture diagram, screenshots and guides."],
        ["tests/test_dashboard.py, requirements-dev.txt", "AppTest and pytest regression coverage and its dependencies."],
        [".streamlit/config.toml, requirements.txt", "Theme configuration and pinned runtime dependencies."],
    ])
    body("The regression suite checks both risk classifications, quiz navigation, CVI boundaries, aggregate charts "
         "and archive contents. With authorized data, it also verifies the snapshot and reproduced pipeline against "
         "the original analysis. The demonstration guide identifies the illustrative profile used in the screenshots.")
    heading(10, "Data Analysis & Experimental Results", new_page=True)
    n = r["responses"]
    body(f"The rules classified {r['high_risk']}/{n} students ({pct(r['high_risk']/n)}) as High Risk. "
         f"{r['penalized']} of the {r['very_confident']} very confident respondents triggered the confidence "
         f"penalty. The SBI domain item had the lowest accuracy ({r['scenarios']['SBI domain']}/{n}), "
         f"while the fake credit SMS item had the highest ({r['scenarios']['Fake credit SMS']}/{n}).")
    figure(doc, 0, f"Figure 1. Correct scenario responses across all {n} questionnaires.", 5.2)
    body(f"The mean cognitive score was {summary['mean_cognitive']:.2f}/5. "
         f"{summary['cognitive_scores'].get('5', 0)} respondents answered every scenario correctly. "
         "The table presents selected cohort counts from the complete set of distributions shown in the dashboard.")
    counts = summary["distributions"]
    word_table(doc, [
        ["Survey measure", "Reported count"],
        ["Aged 18–20", f"{counts['Age group']['18–20']}/{n}"],
        ["Computer Science / IT / Engineering", f"{counts['Stream']['Computer Science / IT / Engineering']}/{n}"],
        ["Used public Wi-Fi sometimes", f"{counts['Public Wi-Fi usage']['Sometimes']}/{n}"],
        ["Installed third-party APKs", f"{counts['Third-party APK installation']['Yes']}/{n}"],
        ["Always checked URLs", f"{counts['URL check frequency']['Always']}/{n}"],
        ["Reused credentials for most apps", f"{counts['PIN reuse']['Yes, for most apps']}/{n}"],
    ])

    heading_paragraph = doc.add_heading("Prior fraud experience", level=2)
    heading_paragraph.paragraph_format.page_break_before = True
    figure(doc, 1, "Figure 2. Self-reported scam experience involving the respondent or close family.", 4.65)
    body(f"{r['loss']['Lost money']}/{n} reported a loss, {r['loss']['Almost lost']}/{n} reported a near miss "
         f"and {r['loss']['Never']}/{n} selected Never. These responses provide descriptive context.")
    heading_paragraph = doc.add_heading("Model evaluation and confusion matrices", level=2)
    heading_paragraph.paragraph_format.page_break_before = True
    figure(doc, 2, f"Figure 3. Accuracy and High Risk F1 on the same {r['test']}-response holdout.", 5.0)
    body("Precision, recall and F1 use the CVI-defined High Risk class as the positive class.")
    word_table(doc, metric_rows(r))
    body("Confusion matrix entries are ordered as [[TN, FP], [FN, TP]]. Rows are actual CVI classes "
         "(Low, High) and columns are predicted classes (Low, High).")
    word_table(doc, confusion_rows(r))
    train_high = r["high_risk"] - r["test_high_risk"]
    test_high = r["test_high_risk"]
    body(f"The training partition contained {r['train'] - train_high} Low Risk and {train_high} High Risk "
         f"records. The held-out partition contained {r['test'] - test_high} Low Risk and {test_high} High Risk records.")

    heading_paragraph = doc.add_heading("Interpretation and limitations", level=2)
    heading_paragraph.paragraph_format.page_break_before = True
    body(f"Random Forest correctly classified all {r['test']} rule-derived CVI labels on this split. One different "
         f"classification would change accuracy by about {100/r['test']:.1f} percentage points. "
         "Several predictors, including APK installation and PIN reuse, directly contribute to the CVI label. "
         "The reported metrics therefore quantify agreement with the scoring rules on this holdout. The "
         "questionnaire contains no longitudinal outcome, and the prototype’s probabilities were not calibrated.")
    heading(11, "Conclusion")
    body("SCAM-Shield demonstrates a reproducible workflow for combining scam recognition, reported payment "
         "habits and confidence into a CVI. The domain-identification result points to a specific topic for "
         "student awareness training. The model comparison shows how closely profile and behavior responses "
         "recover the study’s CVI-derived label in a small sample. A larger multi-college study could assess "
         "score stability and compare CVI against independently verified fraud outcomes.")
    for index, (filename, title, description) in enumerate(SCREENSHOTS):
        if index % 2 == 0:
            screenshot_heading = doc.add_heading("Appendix — Dashboard screenshots", level=2)
            screenshot_heading.paragraph_format.page_break_before = True
        doc_image(doc, ROOT / "docs" / "screenshots" / f"{filename}.png", f"{title}. {description}", 5.76)
    doc.save(ROOT / "SCAM_Shield_Report.docx")


def presentation(r):
    from PIL import Image

    deck = Presentation()
    deck.core_properties.title = TITLE
    deck.core_properties.author = AUTHOR
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)

    def box(slide, x, y, w, h, fill):
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(fill)
        shape.line.fill.background()
        return shape

    def writing(slide, value, x, y, w, h, size, color=NAVY, bold=False):
        shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        frame = shape.text_frame
        frame.clear()
        frame.word_wrap = True
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        for index, line in enumerate(value.split("\n")):
            p = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
            p.text = line
            p.font.name = "Calibri"
            p.font.size = Pt(size)
            p.font.color.rgb = RGBColor.from_string(color)
            p.font.bold = bold
        return shape

    def slide(title=None, dark=False):
        s = deck.slides.add_slide(deck.slide_layouts[6])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = RGBColor.from_string(NAVY if dark else WHITE)
        box(s, .65, .53, .45, .065, "55CDC4" if dark else TEAL)
        if title:
            writing(s, title, .68, .86, 12, .75, 32, WHITE if dark else NAVY, True)
        writing(s, "SCAM-SHIELD  /  SURAJ SAHANI", .68, 7.02, 9, .24, 10, "B6D2E0" if dark else MUTED)
        writing(s, f"{len(deck.slides):02d}", 11.94, 7.02, .8, .24, 10,
                "B6D2E0" if dark else MUTED)
        return s

    def card(s, title, content, x, y, w, h, size=20):
        box(s, x, y, w, h, PALE)
        writing(s, title, x+.23, y+.2, w-.46, .46, 21, TEAL, True)
        writing(s, content, x+.23, y+.78, w-.46, h-.9, size)

    def pic(s, index, x, y, width):
        s.shapes.add_picture(str(ROOT / CHARTS[index]), Inches(x), Inches(y), width=Inches(width))

    def fitted_picture(s, path, x, y, w, h):
        with Image.open(path) as image:
            ratio = image.width / image.height
        width = min(w, h * ratio)
        height = width / ratio
        s.shapes.add_picture(str(path), Inches(x + (w-width)/2), Inches(y + (h-height)/2),
                             width=Inches(width), height=Inches(height))

    def slide_table(s, rows, x, y, widths, h, *, size=16):
        table = s.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(h)).table
        for index, width in enumerate(widths):
            table.columns[index].width = Inches(width)
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                cell = table.cell(i, j)
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor.from_string(NAVY if i == 0 else PALE)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.text = value
                for p in cell.text_frame.paragraphs:
                    p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
                    p.font.name = "Calibri"
                    p.font.size = Pt(size)
                    p.font.bold = i == 0
                    p.font.color.rgb = RGBColor.from_string(WHITE if i == 0 else NAVY)

    s = slide(dark=True)
    writing(s, "1. Research Title", .70, .68, 10, .30, 15, "55CDC4", True)
    writing(s, "SCAM-Shield", .68, 1.02, 12, 1.05, 62, WHITE, True)
    writing(s, TITLE.split(": ", 1)[1], .72, 2.3, 11.8, 2.05, 34, "D7EAF2")
    writing(s, AUTHOR, .72, 5.06, 11, .52, 27, "55CDC4", True)
    writing(s, f"{PROGRAM}  ·  Individual submission\n{COLLEGE}", .72, 5.72, 11.9, .8, 20, WHITE)

    s = slide("2. Introduction and 3. Problem Statement")
    card(s, "Where students encounter scams",
         "UPI and phishing scams can turn routine interactions into payment requests, "
         "credential theft or malicious app installs.", .68, 1.95, 5.88, 3.4, 24)
    card(s, "Research question",
         "How can a survey combine scam recognition, confidence and payment habits to flag vulnerability? "
         "How well do classifiers reproduce that label from profile and habits?", 6.77, 1.95, 5.88, 3.4, 23)
    writing(s, f"{r['responses']} student responses  •  Five scenarios  •  Three classifiers",
            .7, 5.92, 12, .5, 21, TEAL, True)

    s = slide("4. Research Objectives, 5. Scope and 6. Research Gap")
    card(s, "Research objectives", "Measure scenario recognition, score reported habits, compare three models "
         "and demonstrate personalized feedback.", .68, 1.92, 3.85, 4, 21)
    card(s, "Scope", f"{r['responses']} questionnaire responses for a Mumbai college-student study. "
         "The study uses a one-time survey and a rule-defined label.", 4.74, 1.92, 3.85, 4, 21)
    card(s, "Overconfidence gap", "Add two points when a very confident respondent answers three or fewer "
         "of five scenarios correctly.", 8.8, 1.92, 3.85, 4, 21)

    s = slide("7. Methodology and Cyber Vulnerability Index")
    box(s, .68, 1.82, 11.97, 1.2, NAVY)
    writing(s, FORMULA, .94, 2.04, 11.45, .72, 35, WHITE, True)
    card(s, "C_score", "One point per correctly recognized scam scenario (0–5).", .68, 3.32, 3.85, 2.32)
    card(s, "B_score", "Sum of weighted points for APKs, public Wi-Fi, URL checks and PIN reuse.",
         4.74, 3.32, 3.85, 2.32)
    card(s, "O_gap", "Two points for very high confidence with a cognitive score of three or less.",
         8.8, 3.32, 3.85, 2.32)
    writing(s, "CVI ≥ 6 → High Risk (1)     •     CVI < 6 → Low Risk (0)", .72, 6.06, 12, .49, 24, TEAL, True)

    s = slide("8. System Architecture")
    fitted_picture(s, ARCHITECTURE, .55, 1.50, 12.23, 5.32)

    s = slide("9. Tools, Technologies and Project Structure")
    slide_table(s, [
        ["Files", "Role"],
        ["app.py, assessment.py, dashboard_ui.py", "Streamlit interface, prediction, quiz and feedback"],
        ["research_dashboard.py, research_summary.json", "Interactive charts and shareable aggregate results"],
        ["train_and_visualize.py, results.json, model pickle", "scikit-learn workflow and original research artifacts"],
        ["generate_submission.py, docs/", "Report, presentation, diagram and demonstration materials"],
        ["tests/test_dashboard.py, requirements-dev.txt", "Streamlit AppTest and pytest regression tests"],
    ], .69, 1.85, [5.1, 6.85], 3.59, size=18)
    writing(s, "Run the extracted ZIP with Python 3.12. The private survey enables subgroup filtering and "
            "evaluation reproduction in an authorized copy.", .72, 5.75, 11.8, .8, 21, TEAL)

    s = slide("10. Data Analysis and Experimental Results")
    pic(s, 0, .59, 1.84, 6.23)
    pic(s, 1, 6.87, 1.65, 5.78)
    n = r["responses"]
    writing(s, f"SBI domain recognition was lowest ({r['scenarios']['SBI domain']}/{n}). "
            f"{r['loss']['Lost money']}/{n} reported a loss for themselves or close family.",
            .72, 5.65, 11.8, .65, 21)
    writing(s, f"{r['penalized']}/{r['very_confident']} very confident respondents met the penalty rule.",
            .72, 6.35, 11.8, .44, 20, TEAL, True)

    s = slide("Holdout Classification Metrics")
    slide_table(s, metric_rows(r), .69, 1.85, [3.51, 2.11, 2.11, 2.11, 2.11], 2.70, size=20)
    writing(s, "Precision, recall and F1 use the CVI-defined High Risk class as positive.", .72, 4.85, 11.8, .55, 22)
    writing(s, f"Random Forest matched all {r['test']} held-out CVI labels. Several inputs contribute "
            "to the rule that defines those labels.", .72, 5.60, 11.8, .95, 22, TEAL, True)

    s = slide("Confusion Matrices and Data Partitions")
    for index, (model, metrics) in enumerate(r["metrics"].items()):
        x = .69 + 4.03 * index
        writing(s, model, x, 1.87, 3.78, .55, 22, TEAL, True)
        matrix = metrics["Confusion matrix"]
        rows = [["Actual class", "Pred. Low", "Pred. High"],
                ["Low", *map(str, matrix[0])], ["High", *map(str, matrix[1])]]
        slide_table(s, rows, x, 2.52, [1.33, 1.22, 1.23], 1.84, size=14)
    train_high = r["high_risk"] - r["test_high_risk"]
    test_high = r["test_high_risk"]
    writing(s, f"Training  {r['train']} records ({r['train'] - train_high} Low, {train_high} High)", .72, 4.85, 11.8, .52, 22)
    writing(s, f"Held out  {r['test']} records ({r['test'] - test_high} Low, {test_high} High)", .72, 5.45, 11.8, .52, 22)
    writing(s, "One stratified split with random_state = 42", .72, 6.16, 11.8, .44, 19, TEAL, True)

    s = slide("11. Conclusion", dark=True)
    writing(s, "Study contribution", .72, 1.94, 5.8, .52, 28, "55CDC4", True)
    writing(s, "The CVI combines recognition, habits and confidence into a reproducible score. "
            "Domain recognition was the weakest scenario and a priority for student awareness training.",
            .72, 2.62, 5.8, 2.45, 22, WHITE)
    writing(s, "Limits and future research", 7.02, 1.94, 5.5, .52, 28, "55CDC4", True)
    writing(s, "The project used a small local sample and uncalibrated probabilities. Future work should "
            "recruit across colleges and validate the score against independently verified fraud outcomes.",
            7.02, 2.62, 5.52, 2.45, 22, WHITE)
    writing(s, "Launch locally with  python -m streamlit run app.py", .72, 5.91, 11.9, .51, 22, "B6D2E0")

    screenshot_metadata = {filename: (title, description) for filename, title, description in SCREENSHOTS}
    galleries = (
        ("Home and Risk Assessment", ("home", "risk_assessment")),
        ("Fraud Quiz and Answer Review", ("fraud_quiz", "quiz_review")),
        ("Calculated Cyber Vulnerability Index", ("cvi_breakdown",)),
        ("Survey Analytics — Profile and Habits", ("research_profile", "research_habits")),
        ("Survey Analytics — Experience and Awareness", ("research_fraud_experience", "research_awareness")),
        ("Dashboard Model Evaluation", ("model_performance", "model_confusion_matrix")),
        ("Recommendations and Project Downloads", ("recommendations", "about_downloads")),
    )
    for title, views in galleries:
        s = slide(title, dark=True)
        for index, filename in enumerate(views):
            label, description = screenshot_metadata[filename]
            path = ROOT / "docs" / "screenshots" / f"{filename}.png"
            if len(views) == 1:
                fitted_picture(s, path, .70, 1.63, 11.95, 4.55)
                writing(s, description, .72, 6.37, 11.9, .44, 17, "D7EAF2")
            else:
                x = .71 + 6.02 * index
                writing(s, label, x, 1.80, 5.82, .60, 18, "55CDC4", True)
                fitted_picture(s, path, x, 2.54, 5.82, 3.99)
    deck.save(ROOT / "SCAM_Shield_Presentation.pptx")


if __name__ == "__main__":
    snapshot = json.loads((ROOT / "research_summary.json").read_text(encoding="utf-8"))
    architecture_diagram()
    report(snapshot["evaluation"], snapshot["survey"])
    presentation(snapshot["evaluation"])
