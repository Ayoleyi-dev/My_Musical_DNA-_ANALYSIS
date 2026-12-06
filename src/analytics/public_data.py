"""Load the public-safe marts (data/public/). Notebooks use only these, so they run
for anyone who clones the repo, with or without the raw exports."""
import pandas as pd

from src.config import REPO_ROOT

PUBLIC_DIR = REPO_ROOT / "data" / "public"


def mart(name):
    return pd.read_csv(PUBLIC_DIR / (name + ".csv"), keep_default_na=True)


def metrics():
    """AuditMetrics as {metric: value} (numeric values as float, text values as str)."""
    df = pd.read_csv(PUBLIC_DIR / "audit_metrics.csv")
    return {r.metric: (r.value if pd.notna(r.value) else r.text_value) for r in df.itertuples()}
