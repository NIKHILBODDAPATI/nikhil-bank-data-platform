"""
Nikhil Bank — ML Churn Prediction Model
Step 4: Predict which customers are likely to churn
"""

import pandas as pd
import numpy as np
import sqlite3
import os
import warnings
warnings.filterwarnings("ignore")

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (classification_report, confusion_matrix,
                             roc_auc_score, accuracy_score)

DB_PATH     = os.path.join(os.path.dirname(__file__), "../2_etl_pipeline/nikhil_bank.db")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(RESULTS_DIR, exist_ok=True)

def load_features():
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql("SELECT * FROM mart_kpis", conn)
    conn.close()
    return df

def prepare_features(df):
    print("🔧 Preparing features...")

    features = [
        "age", "monthly_income_eur", "deduction_rate_pct", "credit_score",
        "tenure_days", "total_transactions", "total_spent_eur",
        "total_invested_eur", "avg_transaction_value", "unique_retailers",
        "portfolio_value", "investment_return_eur", "days_since_last_tx",
        "engagement_score", "risk_profile", "age_group", "income_segment",
        "bank_partner", "city", "occupation"
    ]

    target = "is_churned"

    # Encode categoricals
    le = LabelEncoder()
    cat_cols = ["risk_profile", "age_group", "income_segment",
                "bank_partner", "city", "occupation"]

    df_model = df[features + [target]].copy()
    df_model = df_model.fillna(0)

    for col in cat_cols:
        df_model[col] = le.fit_transform(df_model[col].astype(str))

    X = df_model[features]
    y = df_model[target]

    print(f"   Features : {len(features)}")
    print(f"   Samples  : {len(df_model)}")
    print(f"   Churn    : {y.sum()} ({y.mean()*100:.1f}%)")
    print(f"   No Churn : {(1-y).sum()} ({(1-y.mean())*100:.1f}%)")
    return X, y, features

def train_models(X, y):
    print("\n🤖 Training Models...")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler  = StandardScaler()
    X_train_sc = scaler.fit_transform(X_train)
    X_test_sc  = scaler.transform(X_test)

    models = {
        "Logistic Regression" : LogisticRegression(random_state=42, max_iter=500),
        "Random Forest"       : RandomForestClassifier(n_estimators=100, random_state=42),
        "Gradient Boosting"   : GradientBoostingClassifier(n_estimators=100, random_state=42),
    }

    results = {}
    best_model_name = None
    best_auc = 0

    for name, model in models.items():
        print(f"\n   Training {name}...")
        if name == "Logistic Regression":
            model.fit(X_train_sc, y_train)
            y_pred      = model.predict(X_test_sc)
            y_pred_prob = model.predict_proba(X_test_sc)[:, 1]
        else:
            model.fit(X_train, y_train)
            y_pred      = model.predict(X_test)
            y_pred_prob = model.predict_proba(X_test)[:, 1]

        acc = accuracy_score(y_test, y_pred)
        auc = roc_auc_score(y_test, y_pred_prob)

        print(f"   Accuracy : {acc:.4f}")
        print(f"   ROC-AUC  : {auc:.4f}")

        results[name] = {
            "model"      : model,
            "accuracy"   : acc,
            "auc"        : auc,
            "y_pred"     : y_pred,
            "y_pred_prob": y_pred_prob,
            "y_test"     : y_test,
        }

        if auc > best_auc:
            best_auc        = auc
            best_model_name = name

    print(f"\n🏆 Best Model: {best_model_name} (AUC: {best_auc:.4f})")
    return results, best_model_name, X_test, y_test, scaler

def feature_importance(model, feature_names):
    if hasattr(model, "feature_importances_"):
        imp = pd.DataFrame({
            "feature"   : feature_names,
            "importance": model.feature_importances_
        }).sort_values("importance", ascending=False)
        return imp
    return None

def generate_churn_predictions(df, best_model, feature_names, scaler, model_name):
    print("\n🎯 Generating Churn Risk Scores for All Customers...")

    cat_cols = ["risk_profile", "age_group", "income_segment",
                "bank_partner", "city", "occupation"]
    le = LabelEncoder()

    X_all = df[feature_names].copy().fillna(0)
    for col in cat_cols:
        if col in X_all.columns:
            X_all[col] = le.fit_transform(X_all[col].astype(str))

    if model_name == "Logistic Regression":
        churn_prob = best_model.predict_proba(scaler.transform(X_all))[:, 1]
    else:
        churn_prob = best_model.predict_proba(X_all)[:, 1]

    predictions = df[["customer_id", "full_name", "city", "status",
                       "deduction_rate_pct", "total_invested_eur",
                       "portfolio_value", "engagement_score",
                       "days_since_last_tx"]].copy()

    predictions["churn_probability"] = churn_prob.round(4)
    predictions["churn_risk"]        = pd.cut(
        predictions["churn_probability"],
        bins=[0, 0.3, 0.6, 1.0],
        labels=["Low", "Medium", "High"]
    )

    # Sort by risk
    predictions = predictions.sort_values("churn_probability", ascending=False)

    high_risk  = (predictions["churn_risk"] == "High").sum()
    med_risk   = (predictions["churn_risk"] == "Medium").sum()
    low_risk   = (predictions["churn_risk"] == "Low").sum()

    print(f"   🔴 High Risk   : {high_risk:,} customers")
    print(f"   🟡 Medium Risk : {med_risk:,} customers")
    print(f"   🟢 Low Risk    : {low_risk:,} customers")
    return predictions

def run_ml():
    print("\n" + "="*55)
    print("  🤖 NIKHIL BANK — CHURN PREDICTION MODEL")
    print("="*55)

    # Load
    df = load_features()
    print(f"✅ Loaded {len(df)} customer records")

    # Prepare
    X, y, feature_names = prepare_features(df)

    # Train
    results, best_model_name, X_test, y_test, scaler = train_models(X, y)

    # Best model details
    best = results[best_model_name]
    print(f"\n📋 Classification Report — {best_model_name}:")
    print(classification_report(best["y_test"], best["y_pred"],
                                target_names=["No Churn", "Churn"]))

    # Feature importance
    print("📊 Top 10 Churn Predictors:")
    imp = feature_importance(best["model"], feature_names)
    if imp is not None:
        print(imp.head(10).to_string(index=False))
        imp.to_csv(f"{RESULTS_DIR}/feature_importance.csv", index=False)

    # Generate predictions
    predictions = generate_churn_predictions(
        df, best["model"], feature_names, scaler, best_model_name
    )

    # Save results
    predictions.to_csv(f"{RESULTS_DIR}/churn_predictions.csv", index=False)

    # Model comparison
    comparison = pd.DataFrame({
        "Model"   : list(results.keys()),
        "Accuracy": [r["accuracy"] for r in results.values()],
        "ROC-AUC" : [r["auc"] for r in results.values()],
    }).round(4)
    comparison.to_csv(f"{RESULTS_DIR}/model_comparison.csv", index=False)

    print(f"\n📊 Model Comparison:")
    print(comparison.to_string(index=False))

    print(f"\n💾 Results saved to {RESULTS_DIR}/")
    print("\n✅ Step 4 Complete — ML Churn Model done!")

    # Top 10 highest risk customers
    print("\n🚨 Top 10 Highest Churn Risk Customers:")
    top10 = predictions[predictions["status"] == "Active"].head(10)[
        ["customer_id", "full_name", "city", "churn_probability",
         "churn_risk", "days_since_last_tx", "total_invested_eur"]
    ]
    print(top10.to_string(index=False))
    return predictions

if __name__ == "__main__":
    run_ml()
