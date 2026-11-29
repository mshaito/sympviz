# SympViz

SympViz is a Streamlit app for exploring the supplied SympScan disease and symptom files. It includes symptom search, disease comparison, disease profiles, and a dataset overview.

## Run locally

1. Create and activate a Python virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Start the app: `streamlit run app.py`

## Included data

The `data/` folder contains the 100-disease symptom matrix and its companion description, medication, precautions, diet, and workout CSV files. These are the supplied files, copied without changing their contents.

Source: [SympScan on Kaggle](https://www.kaggle.com/datasets/behzadhassan/sympscan-symptomps-to-disease).

## Interpretation

The charts summarize records in the supplied dataset. They do not estimate real-world disease prevalence, diagnose conditions, or validate treatment recommendations. Medication, diet, precaution, and activity entries are displayed as supplied and are not checked for clinical safety or effectiveness.
