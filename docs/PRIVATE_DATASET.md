# Private survey dataset

The original `survey.csv` contains one row per respondent and is retained in the restricted research copy. It is supplied separately by the project owner to authorized researchers. The downloadable ZIP contains only full-cohort category counts, scenario totals, cognitive score counts, and evaluation aggregates. It contains no respondent rows or cross-tabulations combining questionnaire fields.

## File requirements

- Use the original UTF-8 CSV, with or without a UTF-8 BOM. Preserve the header row, original questionnaire order, and all 35 complete responses.
- Column positions are zero-based. Position 0 is the unused timestamp column. Positions 1–9 contain profile and habit fields. Position 10 records prior fraud experience. Positions 11–15 contain the five scenario responses.
- Keep the file at the root of the restricted project copy. The loader normalizes whitespace, removes blank rows, and rejects incomplete response rows. Avoid placing the survey file in shared archives or public deployments.

## Authorized reproduction

Run these commands from the restricted project root with the Python 3.12 virtual environment active.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m research_dashboard
python generate_submission.py
```

The test suite compares the saved estimator with one fitted from the original survey and checks the published metrics against the original holdout. Exporting the snapshot writes `research_summary.json`. Generating the Office files reads the snapshot and existing charts and screenshots. These commands preserve the fitted pipeline and original `results.json`.

An authorized researcher who intends to recreate the model and original figures can use `python train_and_visualize.py --output <separate-directory>` with the original file in place. This keeps the research artifacts in the restricted working copy intact. Use the original pinned estimator dependency for comparisons.
