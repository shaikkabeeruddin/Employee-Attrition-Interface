# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict
import pathlib
import pandas as pd
import joblib
import numpy as np
from pydantic import BaseModel

BASE_DIR = pathlib.Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

RAW_PATH = DATA_DIR / "HREmployeeAttrition.csv"
PRED_PATH = DATA_DIR / "employeeattritionpredictions.csv"
MODEL_PATH = DATA_DIR / "attritionmodel.pkl"
FEATURES_PATH = DATA_DIR / "featurenames.pkl"

app = FastAPI(title="Employee Attrition Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def load_raw() -> pd.DataFrame:
    return pd.read_csv(RAW_PATH)

def load_predictions() -> pd.DataFrame:
    return pd.read_csv(PRED_PATH)

try:
    best_model = joblib.load(MODEL_PATH)
    feature_names = joblib.load(FEATURES_PATH)
except Exception:
    best_model = None
    feature_names = None


# ---------- Summary metrics ----------

@app.get("/metrics/summary")
def summary() -> Dict:
    df = load_raw()
    total = len(df)
    left = (df["Attrition"] == "Yes").sum()
    stay = total - left
    rate = left / total * 100 if total else 0
    return {
        "total_employees": int(total),
        "left_employees": int(left),
        "staying_employees": int(stay),
        "attrition_rate": round(rate, 1),
    }


# ---------- Risk metrics & tables ----------

@app.get("/metrics/risk-distribution")
def risk_distribution() -> List[Dict]:
    df = load_predictions()
    counts = df["RiskLevel"].value_counts().to_dict()
    total = len(df)
    out = []
    for level, cnt in counts.items():
        out.append(
            {
                "risk_level": level,
                "count": int(cnt),
                "percentage": round(cnt / total * 100, 1) if total else 0,
            }
        )
    # Order HIGH > MEDIUM > LOW
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    return sorted(out, key=lambda x: order.get(x["risk_level"], 99))


@app.get("/metrics/top-high-risk")
def top_high_risk(limit: int = 20) -> List[Dict]:
    df = load_predictions()
    high = df[df["RiskLevel"] == "HIGH"].copy()
    high = high.sort_values("AttritionRiskScore", ascending=False).head(limit)

    cols = [
        "EmployeeNumber",
        "Age",
        "Department",
        "JobRole",
        "JobLevel",
        "MonthlyIncome",
        "YearsAtCompany",
        "AttritionRiskScore",
        "RiskLevel",
    ]
    cols = [c for c in cols if c in high.columns]
    return high[cols].to_dict(orient="records")


@app.get("/metrics/risk-by-department")
def risk_by_department() -> List[Dict]:
    df = load_predictions()
    if "AttritionActual" not in df.columns:
        df["AttritionActual"] = (df["Attrition"] == "Yes").astype(int)

    grouped = (
        df.groupby("Department")
        .agg(
            avg_risk=("AttritionRiskScore", "mean"),
            total_employees=("EmployeeNumber", "count"),
            actual_attrition=("AttritionActual", "sum"),
        )
        .reset_index()
    )
    grouped["attrition_rate"] = grouped["actual_attrition"] / grouped["total_employees"] * 100
    grouped["avg_risk"] = grouped["avg_risk"].round(3)
    grouped["attrition_rate"] = grouped["attrition_rate"].round(1)

    return grouped.to_dict(orient="records")


@app.get("/metrics/risk-by-jobrole")
def risk_by_jobrole(limit: int = 10) -> List[Dict]:
    df = load_predictions()
    if "AttritionActual" not in df.columns:
        df["AttritionActual"] = (df["Attrition"] == "Yes").astype(int)

    grouped = (
        df.groupby("JobRole")
        .agg(
            avg_risk=("AttritionRiskScore", "mean"),
            actual_attrition=("AttritionActual", "sum"),
            total_employees=("EmployeeNumber", "count"),
        )
        .reset_index()
    )
    grouped["attrition_rate"] = grouped["actual_attrition"] / grouped["total_employees"] * 100
    grouped["avg_risk"] = grouped["avg_risk"].round(3)
    grouped["attrition_rate"] = grouped["attrition_rate"].round(1)

    grouped = grouped.sort_values("avg_risk", ascending=False).head(limit)
    return grouped.to_dict(orient="records")


# ---------- Feature importance ----------

@app.get("/metrics/feature-importance")
def feature_importance(limit: int = 15) -> List[Dict]:
    global best_model, feature_names
    if best_model is None or feature_names is None:
        return []

    if hasattr(best_model, "feature_importances_"):
        importances = best_model.feature_importances_
    elif hasattr(best_model, "coef_"):
        importances = np.abs(best_model.coef_[0])
    else:
        return []

    data = [
        {"feature": name, "importance": float(score)}
        for name, score in zip(feature_names, importances)
    ]
    data = sorted(data, key=lambda x: x["importance"], reverse=True)[:limit]
    return data


# ---------- Single employee prediction ----------

class AttritionInput(BaseModel):
    # Minimal set; extend with your full feature list if needed.
    Age: int
    MonthlyIncome: float
    YearsAtCompany: float
    OverTime: int
    YearsSinceLastPromotion: float
    YearsWithCurrManager: float
    DistanceFromHome: float
    JobSatisfaction: float
    EnvironmentSatisfaction: float
    RelationshipSatisfaction: float

class AttritionPrediction(BaseModel):
    probability: float
    will_attrite: bool

@app.post("/predict-attrition", response_model=AttritionPrediction)
def predict_attrition(payload: AttritionInput):
    if best_model is None or feature_names is None:
        return AttritionPrediction(probability=0.0, will_attrite=False)

    # Build feature vector; missing ones → 0
    data_dict = payload.model_dump()
    row = []
    for fname in feature_names:
        row.append(data_dict.get(fname, 0))

    X = [row]
    proba = best_model.predict_proba(X)[0][1]
    return AttritionPrediction(
        probability=round(float(proba), 4),
        will_attrite=proba >= 0.5,
    )