# backend/train_model.py
import pathlib
import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
import joblib

BASE_DIR = pathlib.Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

RAW_PATH = DATA_DIR / "HREmployeeAttrition.csv"
MODEL_PATH = DATA_DIR / "attritionmodel.pkl"
FEATURES_PATH = DATA_DIR / "featurenames.pkl"
PRED_PATH = DATA_DIR / "employeeattritionpredictions.csv"

def load_raw():
    df = pd.read_csv(RAW_PATH)
    # Standardize column names to match your notebook
    # Your CSV already has correct names from paste.txt.[file:49]
    return df

def encode_and_engineer(df: pd.DataFrame):
    df_prep = df.copy()

    # Target: Attrition → 1 for Yes, 0 for No
    df_prep["Attrition"] = (df_prep["Attrition"] == "Yes").astype(int)

    # Categorical columns (same as notebook).[file:47]
    categorical_cols = [
        "BusinessTravel",
        "Department",
        "EducationField",
        "Gender",
        "JobRole",
        "MaritalStatus",
        "Over18",
        "OverTime",
    ]
    label_encoders = {}
    for col in categorical_cols:
        le = LabelEncoder()
        df_prep[col] = le.fit_transform(df_prep[col])
        label_encoders[col] = le

    # Feature engineering (replicates your notebook).[file:47]
    df_feat = df_prep.copy()
    # 1. IncomePerYear
    df_feat["IncomePerYear"] = df_feat["MonthlyIncome"] / (df_feat["YearsAtCompany"] + 1)
    # 2. PromotionStagnation
    df_feat["PromotionStagnation"] = df_feat["YearsSinceLastPromotion"] / (df_feat["YearsAtCompany"] + 1)
    # 3. ManagerTenureRatio
    df_feat["ManagerTenureRatio"] = df_feat["YearsWithCurrManager"] / (df_feat["YearsAtCompany"] + 1)
    # 4. WorkloadPressure
    df_feat["WorkloadPressure"] = df_feat["OverTime"] * 2 + df_feat["DistanceFromHome"] / 10
    # 5. SatisfactionIndex
    df_feat["SatisfactionIndex"] = (
        df_feat["JobSatisfaction"]
        + df_feat["EnvironmentSatisfaction"]
        + df_feat["RelationshipSatisfaction"]
    ) / 3

    X = df_feat.drop(columns=["Attrition"])
    y = df_feat["Attrition"]

    return df, df_feat, X, y

def train_model():
    df = load_raw()
    _, df_feat, X, y = encode_and_engineer(df)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    model = LogisticRegression(random_state=42, max_iter=1000)
    model.fit(X_train, y_train)

    y_proba = model.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, y_proba)
    print(f"Trained Logistic Regression, AUC = {auc:.3f}")

    # Save model & feature names
    joblib.dump(model, MODEL_PATH)
    joblib.dump(X.columns.tolist(), FEATURES_PATH)
    print("Saved:", MODEL_PATH, FEATURES_PATH)

    # Create predictions for full dataset (like notebook).[file:47]
    full_proba = model.predict_proba(X)[:, 1]
    full_pred = (full_proba >= 0.5).astype(int)

    pred_df = df.copy()
    pred_df["AttritionActual"] = (df["Attrition"] == "Yes").astype(int)
    pred_df["AttritionPredicted"] = full_pred
    pred_df["AttritionRiskScore"] = full_proba

    def risk_level(score):
        if score >= 0.7:
            return "HIGH"
        elif score >= 0.4:
            return "MEDIUM"
        else:
            return "LOW"

    pred_df["RiskLevel"] = pred_df["AttritionRiskScore"].apply(risk_level)
    pred_df.to_csv(PRED_PATH, index=False)
    print("Saved predictions:", PRED_PATH)

if __name__ == "__main__":
    train_model()