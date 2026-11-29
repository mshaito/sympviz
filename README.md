# SympViz

SympViz is a Streamlit app for exploring disease and symptom patterns from the SympScan dataset. It includes symptom search, disease comparison, disease profiles, source-listed guidance, and a dataset overview.

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Start the app: `streamlit run app.py`

On first use, the app downloads the source files from Kaggle and caches them. If you already have the six CSVs, place them in `data/` using these filenames:

- `Diseases_and_Symptoms_dataset.csv`
- `description.csv`
- `medications.csv`
- `precautions.csv`
- `diets.csv`
- `workout.csv`

## Kaggle access

The dataset is public, and KaggleHub may be able to download it without authentication. If Kaggle requires authentication, create an API token in your Kaggle account settings and provide it as `KAGGLE_API_TOKEN`. Locally, set it in an untracked `.streamlit/secrets.toml` file. On Streamlit Community Cloud, enter it in the app's Secrets settings. Never commit a Kaggle token to GitHub.

Source: [SympScan on Kaggle](https://www.kaggle.com/datasets/behzadhassan/sympscan-symptomps-to-disease).

## Interpretation

Charts summarize records in the supplied dataset. They do not estimate real-world disease prevalence or diagnose conditions. Medication, diet, precaution, and activity entries are displayed as supplied and are not checked for clinical safety or effectiveness.
