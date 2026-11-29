from __future__ import annotations

import ast
import os
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
CORE_FILENAME = "Diseases_and_Symptoms_dataset.csv"
REFERENCE_FILENAMES = ["description.csv", "medications.csv", "precautions.csv", "diets.csv", "workout.csv"]
KAGGLE_DATASET = "behzadhassan/sympscan-symptomps-to-disease"
SOURCE_URL = "https://www.kaggle.com/datasets/behzadhassan/sympscan-symptomps-to-disease"

st.set_page_config(page_title="SympViz | Disease & Symptom Explorer", page_icon="🩺", layout="wide")
st.markdown("""
<style>
  .block-container {max-width: 1440px; padding-top: 1.5rem; padding-bottom: 3rem;}
  [data-testid="stSidebar"] {border-right: 1px solid rgba(128,128,128,.18);}
  .hero {padding: 1.25rem 1.5rem; border-radius: 16px; background: linear-gradient(120deg,#e9f5f4,#f3f6fb); margin-bottom: 1rem;}
  .hero h1 {margin: 0 0 .25rem 0; color: #123c4a;}
  .hero p {margin: 0; color: #385463; font-size: 1.02rem;}
  .note {padding: .85rem 1rem; border-left: 4px solid #df9b3f; background: #fff8ed; border-radius: 8px; margin: .75rem 0 1rem 0;}
  .muted {color: #64748b; font-size: .9rem;}
</style>
""", unsafe_allow_html=True)


def normalize_name(value: Any) -> str:
    return " ".join(str(value).strip().casefold().split())


def parse_items(value: Any) -> list[str]:
    if pd.isna(value):
        return []
    if isinstance(value, list):
        return [str(x).strip() for x in value if str(x).strip()]
    text = str(value).strip()
    if not text:
        return []
    try:
        parsed = ast.literal_eval(text)
        if isinstance(parsed, (list, tuple, set)):
            return [str(x).strip() for x in parsed if str(x).strip()]
    except (ValueError, SyntaxError):
        pass
    return [text]


@st.cache_data(show_spinner="Downloading SympScan from Kaggle on first use...")
def download_kaggle_dataset() -> str:
    """Download the public dataset through KaggleHub and return its cached path."""
    token = os.getenv("KAGGLE_API_TOKEN", "").strip()
    try:
        token = token or str(st.secrets.get("KAGGLE_API_TOKEN", "")).strip()
    except Exception:
        # A local secrets file is optional for public datasets that allow anonymous access.
        pass
    if token:
        os.environ["KAGGLE_API_TOKEN"] = token
    try:
        import kagglehub
    except ImportError as exc:
        raise RuntimeError("KaggleHub is missing. Install requirements.txt and restart the app.") from exc
    return str(kagglehub.dataset_download(KAGGLE_DATASET))


def locate_data_file(filename: str, remote_root: Path | None) -> Path:
    local_path = DATA_DIR / filename
    if local_path.is_file():
        return local_path
    if remote_root is None:
        remote_root = Path(download_kaggle_dataset())
    matches = [p for p in remote_root.rglob("*") if p.is_file() and p.name.casefold() == filename.casefold()]
    if not matches:
        raise FileNotFoundError(f"Could not find {filename} in the downloaded Kaggle dataset.")
    return matches[0]


@st.cache_data(show_spinner="Loading SympScan data...")
def load_app_data():
    # Local copies in data/ are used when present. Otherwise, retrieve the source files from Kaggle.
    remote_root: Path | None = None

    def get_file(filename: str) -> Path:
        nonlocal remote_root
        local_path = DATA_DIR / filename
        if local_path.is_file():
            return local_path
        if remote_root is None:
            remote_root = Path(download_kaggle_dataset())
        matches = [p for p in remote_root.rglob("*") if p.is_file() and p.name.casefold() == filename.casefold()]
        if not matches:
            raise FileNotFoundError(f"Could not find {filename} in the Kaggle dataset files.")
        return matches[0]

    core = pd.read_csv(get_file(CORE_FILENAME), low_memory=False)
    core.columns = [str(c).strip() for c in core.columns]
    disease_col = "diseases"
    if disease_col not in core.columns:
        raise ValueError("The symptom dataset must contain a 'diseases' column.")
    symptoms = [c for c in core.columns if c != disease_col]
    core[disease_col] = core[disease_col].astype(str).str.strip()
    for col in symptoms:
        core[col] = pd.to_numeric(core[col], errors="coerce").fillna(0).astype("int8")
    core["_key"] = core[disease_col].map(normalize_name)
    counts = core.groupby(["_key", disease_col], sort=False).size().rename("Records").reset_index()
    matrix = core.groupby("_key", sort=False)[symptoms].mean()
    labels = counts.drop_duplicates("_key").set_index("_key")[disease_col]
    matrix.index = matrix.index.map(lambda key: labels.get(key, key))
    matrix.index.name = "Disease"

    def read_reference(filename: str) -> pd.DataFrame:
        frame = pd.read_csv(get_file(filename), low_memory=False)
        if "Disease" in frame.columns:
            frame["_key"] = frame["Disease"].map(normalize_name)
        return frame

    references = {name: read_reference(name) for name in REFERENCE_FILENAMES}
    counts_by_key = counts.set_index("_key")["Records"]
    return core, symptoms, matrix, labels, counts_by_key, references


try:
    data, symptom_cols, symptom_matrix, disease_labels, records_by_key, refs = load_app_data()
except Exception as exc:
    st.error(f"Could not load SympViz data: {exc}")
    st.info("The app downloads the public dataset from Kaggle on first use. If access requires authentication, add KAGGLE_API_TOKEN to Streamlit Secrets. Never commit the token to GitHub.")
    st.stop()


st.markdown("""
<div class="hero">
  <h1>SympViz</h1>
  <p>Explore symptom patterns and disease records in the SympScan dataset.</p>
</div>
""", unsafe_allow_html=True)

st.sidebar.title("Explore")
page = st.sidebar.radio("Choose a view", [
    "Symptom search", "Compare diseases", "Disease profiles", "Dataset overview"
])
st.sidebar.markdown("---")
st.sidebar.markdown("**Use note**")
st.sidebar.caption("SympViz is for exploring dataset patterns. It does not diagnose conditions or recommend treatment.")
st.sidebar.markdown(f"[SympScan dataset source]({SOURCE_URL})")
st.sidebar.caption("Data are cached after the first download. Add a Kaggle token in Streamlit Secrets only if Kaggle requires authentication.")
st.markdown('<div class="note"><b>For data exploration only.</b> Symptom matches and companion guidance are reproduced from the source files. They are not clinical diagnoses or personalized medical advice.</div>', unsafe_allow_html=True)

# Small reference lookups, keyed by normalized disease name.
def ref_row(filename: str, key: str):
    frame = refs.get(filename, pd.DataFrame())
    if frame.empty or "_key" not in frame:
        return None
    found = frame.loc[frame["_key"] == key]
    return None if found.empty else found.iloc[0]


def row_items(filename: str, key: str, columns: list[str] | None = None) -> list[str]:
    row = ref_row(filename, key)
    if row is None:
        return []
    fields = columns if columns else [c for c in row.index if c not in {"Disease", "_key"}]
    out: list[str] = []
    for field in fields:
        if field not in row.index:
            continue
        out.extend(parse_items(row[field]))
    return out


if page == "Symptom search":
    st.subheader("Explore diseases by selected symptoms")
    st.caption("The score is the percentage of records for each disease that contain the selected symptom combination.")
    c1, c2 = st.columns([3, 1])
    with c1:
        chosen = st.multiselect("Choose one or more symptoms", symptom_cols, placeholder="Start typing a symptom")
    with c2:
        rule = st.selectbox("Match rule", ["Any selected symptom", "All selected symptoms"])
    top_n = st.slider("Diseases to show", min_value=5, max_value=30, value=15, step=5)
    if not chosen:
        st.info("Select symptoms above to see how often they occur in each disease group in this dataset.")
        st.markdown("#### Frequently recorded symptoms")
        overall = data[symptom_cols].mean().sort_values(ascending=False).head(12).rename("Share of records")
        fig = px.bar(overall.sort_values(), orientation="h", labels={"value": "Share of records", "index": "Symptom"}, color_discrete_sequence=["#168b87"])
        fig.update_layout(margin=dict(l=10,r=15,t=10,b=10), xaxis_tickformat=".0%", height=430)
        st.plotly_chart(fig, use_container_width=True)
    else:
        selected_values = data[chosen].eq(1)
        matched = selected_values.any(axis=1) if rule.startswith("Any") else selected_values.all(axis=1)
        summary = pd.DataFrame({"Disease": data["diseases"], "Matched records": matched.astype(int)}).groupby("Disease", as_index=False).agg(
            **{"Matched records": ("Matched records", "sum"), "Total records": ("Matched records", "size")}
        )
        summary["Share of records"] = summary["Matched records"] / summary["Total records"]
        summary = summary.sort_values(["Share of records", "Matched records"], ascending=False).head(top_n)
        fig = px.bar(summary.sort_values("Share of records"), x="Share of records", y="Disease", orientation="h", hover_data=["Matched records", "Total records"], color="Share of records", color_continuous_scale="Teal")
        fig.update_layout(margin=dict(l=10,r=10,t=10,b=10), xaxis_tickformat=".0%", height=max(420, 28*len(summary)), coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(summary, hide_index=True, use_container_width=True, column_config={"Share of records": st.column_config.NumberColumn(format="%.1%%")})

elif page == "Compare diseases":
    st.subheader("Compare symptom patterns across diseases")
    st.caption("Cell color shows the share of records in that disease group where the symptom is present.")
    diseases = sorted(data["diseases"].unique())
    selected_diseases = st.multiselect("Select diseases (up to 15)", diseases, default=diseases[:5], max_selections=15)
    n_symptoms = st.slider("Symptoms to display", min_value=8, max_value=40, value=20, step=4)
    if len(selected_diseases) < 2:
        st.info("Select at least two diseases to compare.")
    else:
        chosen_keys = {normalize_name(x) for x in selected_diseases}
        subset_matrix = symptom_matrix.loc[symptom_matrix.index.map(normalize_name).isin(chosen_keys)]
        top_symptoms = subset_matrix.mean(axis=0).sort_values(ascending=False).head(n_symptoms).index.tolist()
        plot_data = subset_matrix[top_symptoms].copy()
        plot_data.index = plot_data.index.astype(str)
        fig = px.imshow(plot_data, aspect="auto", color_continuous_scale="Teal", zmin=0, zmax=1,
                        labels=dict(x="Symptom", y="Disease", color="Share of records"),
                        title="Symptom presence by disease")
        fig.update_layout(height=max(420, 32*len(plot_data)), margin=dict(l=10,r=10,t=55,b=100), xaxis_tickangle=-50)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("This view summarizes the supplied records. It does not estimate clinical risk.")

elif page == "Disease profiles":
    st.subheader("Disease profiles")
    diseases = sorted(data["diseases"].unique())
    disease = st.selectbox("Choose a disease", diseases)
    key = normalize_name(disease)
    n = int(records_by_key.get(key, 0))
    m1, m2 = st.columns(2)
    m1.metric("Records in this dataset", f"{n:,}")
    m2.metric("Symptoms tracked", f"{len(symptom_cols):,}")
    desc = ref_row("description.csv", key)
    if desc is not None and "Description" in desc.index and pd.notna(desc["Description"]):
        st.markdown("#### About")
        st.write(str(desc["Description"]))
    profile = symptom_matrix.loc[disease].sort_values(ascending=False).head(15).sort_values()
    fig = px.bar(profile, x=profile.values, y=profile.index, orientation="h", labels={"x": "Share of records", "y": "Symptom"}, color_discrete_sequence=["#168b87"])
    fig.update_layout(margin=dict(l=10,r=10,t=15,b=10), xaxis_tickformat=".0%", height=440)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("#### Source-listed guidance")
    left, right = st.columns(2)
    with left:
        st.markdown("**Medication and therapy entries**")
        items = row_items("medications.csv", key)
        st.write("\n".join(f"• {item}" for item in items) if items else "No matching entries found.")
        st.markdown("**Precautions**")
        items = row_items("precautions.csv", key)
        st.write("\n".join(f"• {item}" for item in items) if items else "No matching entries found.")
    with right:
        st.markdown("**Diet entries**")
        items = row_items("diets.csv", key)
        st.write("\n".join(f"• {item}" for item in items) if items else "No matching entries found.")
        st.markdown("**Workout and activity entries**")
        items = row_items("workout.csv", key)
        st.write("\n".join(f"• {item}" for item in items) if items else "No matching entries found.")
    st.caption("These entries are copied from the supplied companion files. SympViz does not verify their safety, suitability, or effectiveness.")

else:
    st.subheader("Dataset overview")
    disease_counts = data["diseases"].value_counts().rename_axis("Disease").reset_index(name="Records")
    a, b, c = st.columns(3)
    a.metric("Disease labels", f"{data['diseases'].nunique():,}")
    b.metric("Symptom fields", f"{len(symptom_cols):,}")
    c.metric("Dataset records", f"{len(data):,}")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Records by disease")
        fig = px.bar(disease_counts.head(25).sort_values("Records"), x="Records", y="Disease", orientation="h", color_discrete_sequence=["#286c83"])
        fig.update_layout(height=650, margin=dict(l=5,r=10,t=15,b=10))
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Showing the 25 disease labels with the most records.")
    with right:
        st.markdown("#### Most frequently recorded symptoms")
        freq = data[symptom_cols].mean().sort_values(ascending=False).head(20).sort_values()
        fig = px.bar(freq, x=freq.values, y=freq.index, orientation="h", labels={"x": "Share of records", "y": "Symptom"}, color_discrete_sequence=["#168b87"])
        fig.update_layout(height=650, margin=dict(l=5,r=10,t=15,b=10), xaxis_tickformat=".0%")
        st.plotly_chart(fig, use_container_width=True)
    st.markdown("#### Data notes")
    st.write(f"The symptom table contains {len(data):,} rows, {data['diseases'].nunique()} disease labels, and {len(symptom_cols)} binary symptom fields. Percentages in the app describe this dataset's records only.")
    st.markdown(f"Source: [SympScan on Kaggle]({SOURCE_URL})")
