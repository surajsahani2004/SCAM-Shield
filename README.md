# SCAM-Shield

M.Sc. Computer Science Part 1 research prototype by Suraj Sahani, Kirti M. Doongursee College, Mumbai. The dashboard measures scam recognition and reported payment habits using a rule-based Cyber Vulnerability Index (CVI). A fitted Random Forest estimates the survey-defined High Risk class from profile and habit inputs.

## Run the shared project

Extract the ZIP, open a terminal in the extracted folder, and use Python 3.12. The shared application runs with the included fitted model and an aggregate research snapshot.

Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

macOS or Linux

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Open the local URL printed by Streamlit. An internet connection is required for the initial dependency installation and for opening the official resources linked from the app.

## Deploy on Streamlit Community Cloud

1. Sign in at [Streamlit Community Cloud](https://share.streamlit.io/) with the GitHub account that administers the repository.
2. Select **Create app** and choose the option to deploy an existing app. Enter the repository `surajsahani2004/SCAM-Shield`, branch `main`, and main file path `app.py`.
3. In **Advanced settings**, select **Python 3.12** and save. The public dashboard uses the bundled model and aggregate results and requires no secrets.
4. Select **Deploy**. After the app starts, check the home indicators, submit an assessment, and open the research and model-performance pages.

Community Cloud installs the root `requirements.txt` and reads `.streamlit/config.toml`. Keep the participant-level survey in the restricted research copy. [Streamlit deployment documentation](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)

## Deploy on Render

Open [Deploy SCAM-Shield to Render](https://render.com/deploy?repo=https://github.com/surajsahani2004/SCAM-Shield), connect the GitHub repository if prompted, and apply the Blueprint. It creates one Free Python web service in Singapore and uses Python 3.12. The build installs binary wheels from `requirements.txt`, and the service listens on Render’s assigned port. The app requires no secrets. Use **Manual Deploy** in Render to release later commits.

## Research modes

The shared ZIP includes the fitted pipeline, whole-cohort charts and aggregate evaluation results. Authorized researchers can supply the separately controlled survey file to enable subgroup filtering and reproduce the holdout evaluation. The shared ZIP excludes participant-level records. [Private dataset requirements](docs/PRIVATE_DATASET.md)

The Random Forest correctly classified 11 of 11 held-out CVI-derived labels in one stratified split. Several behavioral predictors also contribute to the label. The study used a local sample and did not measure verified future fraud outcomes. Model probabilities are uncalibrated.

## Tests and reproducibility

With the virtual environment active, run:

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The private data reproduction test runs only when the authorized survey file is available. To regenerate the aggregate snapshot and Office documents, see the private dataset guide. Load the project pickle only from a trusted source.

## Project structure

```text
app.py                         Navigation, home and downloads
assessment.py                  Prediction, quiz, CVI and recommendations
dashboard_ui.py                Theme helpers and Plotly components
research_dashboard.py          Aggregate analytics and evaluation
train_and_visualize.py         Original scoring, training and research figures
generate_submission.py         Word, PowerPoint and architecture diagram
.streamlit/config.toml         Dashboard theme
research_summary.json          Whole-cohort distributions and evaluation counts
results.json                   Original published evaluation summary
scam_shield_model.pkl          Original fitted Random Forest pipeline
chart1_scenarios.png           Published scenario recognition figure
chart2_victimization.png       Published fraud experience figure
chart3_ml_comparison.png       Published classifier comparison figure
SCAM_Shield_Report.docx        Eleven-section research report
SCAM_Shield_Presentation.pptx  Research presentation and dashboard walkthrough
requirements.txt               Runtime dependencies
requirements-dev.txt           Runtime and test dependencies
tests/test_dashboard.py        AppTest and scoring regression suite
docs/                          Guides, architecture diagram and screenshot gallery
```

[Demonstration guide](docs/DEMONSTRATION_GUIDE.md) · [Viva questions and answers](docs/VIVA_QUESTIONS.md) · [System architecture](docs/system_architecture.png)
