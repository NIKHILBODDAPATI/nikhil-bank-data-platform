"""
Nikhil Bank — ETL Pipeline
Step 2: Extract → Transform → Load
Simulates an Apache Airflow-style ETL pipeline
"""

import pandas as pd
import numpy as np
import sqlite3
import os
import json
from datetime import datetime

# ── Paths ──
BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
DATA_DIR  = os.path.join(BASE_DIR, "../1_data_generation/data")
DB_PATH   = os.path.join(BASE_DIR, "nikhil_bank.db")
LOG_PATH  = os.path.join(BASE_DIR, "pipeline_log.json")

logs = []

def log(task, status, message, records=None):
    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "task"     : task,
        "status"   : status,
        "message"  : message,
        "records"  : records
    }
    logs.append(entry)
    icon = "✅" if status == "SUCCESS" else "❌" if status == "FAILED" else "🔄"
    print(f"  {icon} [{task}] {message}" + (f" ({records} records)" if records else ""))

# ══════════════════════════════════════════
# EXTRACT TASKS
# ══════════════════════════════════════════
def extract_customers():
    log("extract_customers", "RUNNING", "Reading customers.csv...")
    path = os.path.join(DATA_DIR, "customers.csv")
    df   = pd.read_csv(path)
    log("extract_customers", "SUCCESS", "Customers extracted", len(df))
    return df

def extract_transactions():
    log("extract_transactions", "RUNNING", "Reading transactions.csv...")
    path = os.path.join(DATA_DIR, "transactions.csv")
    df   = pd.read_csv(path)
    log("extract_transactions", "SUCCESS", "Transactions extracted", len(df))
    return df

def extract_investments():
    log("extract_investments", "RUNNING", "Reading investments.csv...")
    path = os.path.join(DATA_DIR, "investments.csv")
    df   = pd.read_csv(path)
    log("extract_investments", "SUCCESS", "Investments extracted", len(df))
    return df

# ══════════════════════════════════════════
# TRANSFORM TASKS
# ══════════════════════════════════════════
def transform_customers(df):
    log("transform_customers", "RUNNING", "Cleaning & enriching customer data...")
    original = len(df)

    # Data type fixes
    df["join_date"]           = pd.to_datetime(df["join_date"])
    df["monthly_income_eur"]  = df["monthly_income_eur"].round(2)
    df["credit_score"]        = df["credit_score"].clip(300, 850)

    # Derived fields
    df["age_group"] = pd.cut(df["age"],
        bins=[0, 25, 35, 45, 55, 100],
        labels=["18-25", "26-35", "36-45", "46-55", "55+"]
    )

    df["income_segment"] = pd.cut(df["monthly_income_eur"],
        bins=[0, 1500, 2500, 4000, 6000, 99999],
        labels=["Low", "Lower-Mid", "Mid", "Upper-Mid", "High"]
    )

    df["tenure_days"] = (pd.Timestamp("2025-04-01") - df["join_date"]).dt.days

    df["is_churned"]  = (df["status"] == "Churned").astype(int)
    df["is_active"]   = (df["status"] == "Active").astype(int)

    # Remove duplicates
    df = df.drop_duplicates(subset=["customer_id"])

    log("transform_customers", "SUCCESS",
        f"Customers transformed. Removed {original - len(df)} duplicates", len(df))
    return df

def transform_transactions(df):
    log("transform_transactions", "RUNNING", "Cleaning & enriching transaction data...")

    df["transaction_date"] = pd.to_datetime(df["transaction_date"])
    df["amount_eur"]       = df["amount_eur"].round(2)
    df["micro_investment_eur"] = df["micro_investment_eur"].round(4)

    # Only process completed transactions
    df_clean = df[df["status"] == "Completed"].copy()

    # Time features
    df_clean["year"]         = df_clean["transaction_date"].dt.year
    df_clean["month"]        = df_clean["transaction_date"].dt.month
    df_clean["day_of_week"]  = df_clean["transaction_date"].dt.day_name()
    df_clean["hour"]         = df_clean["transaction_date"].dt.hour
    df_clean["is_weekend"]   = df_clean["transaction_date"].dt.dayofweek.isin([5, 6]).astype(int)

    # Amount buckets
    df_clean["amount_bucket"] = pd.cut(df_clean["amount_eur"],
        bins=[0, 20, 50, 100, 200, 500, 99999],
        labels=["<€20", "€20-50", "€50-100", "€100-200", "€200-500", "€500+"]
    )

    log("transform_transactions", "SUCCESS",
        f"Kept {len(df_clean)} completed transactions from {len(df)} total", len(df_clean))
    return df_clean

def transform_kpis(customers_df, transactions_df, investments_df):
    log("transform_kpis", "RUNNING", "Computing business KPIs...")

    completed_tx = transactions_df.copy()

    # Per-customer aggregates
    cust_tx = completed_tx.groupby("customer_id").agg(
        total_transactions    = ("transaction_id",       "count"),
        total_spent_eur       = ("amount_eur",           "sum"),
        total_invested_eur    = ("micro_investment_eur", "sum"),
        avg_transaction_value = ("amount_eur",           "mean"),
        unique_retailers      = ("retailer",             "nunique"),
        favorite_retailer     = ("retailer",             lambda x: x.value_counts().index[0]),
        favorite_category     = ("category",             lambda x: x.value_counts().index[0]),
        last_transaction_date = ("transaction_date",     "max"),
    ).reset_index()

    cust_tx["total_spent_eur"]    = cust_tx["total_spent_eur"].round(2)
    cust_tx["total_invested_eur"] = cust_tx["total_invested_eur"].round(4)
    cust_tx["avg_transaction_value"] = cust_tx["avg_transaction_value"].round(2)

    # Latest portfolio value per customer
    latest_portfolio = investments_df.sort_values("transaction_month").groupby("customer_id").last()[
        ["portfolio_value", "investment_return_eur"]
    ].reset_index()

    # Merge everything
    kpis = customers_df.merge(cust_tx, on="customer_id", how="left")
    kpis = kpis.merge(latest_portfolio, on="customer_id", how="left")
    kpis = kpis.fillna(0)

    # Days since last transaction (churn signal)
    kpis["last_transaction_date"] = pd.to_datetime(kpis["last_transaction_date"].replace(0, pd.NaT))
    kpis["days_since_last_tx"] = (
        pd.Timestamp("2025-04-01") - kpis["last_transaction_date"]
    ).dt.days.fillna(999)

    # Engagement score (0-100)
    kpis["engagement_score"] = (
        (kpis["total_transactions"].clip(0, 50) / 50 * 40) +
        (kpis["unique_retailers"].clip(0, 10)  / 10 * 20) +
        ((100 - kpis["days_since_last_tx"].clip(0, 100)) / 100 * 40)
    ).round(1)

    log("transform_kpis", "SUCCESS", "KPI table built", len(kpis))
    return kpis

def transform_daily_summary(transactions_df):
    log("transform_daily_summary", "RUNNING", "Building daily summary...")

    daily = transactions_df.copy()
    daily["date"] = daily["transaction_date"].dt.date

    summary = daily.groupby("date").agg(
        num_transactions      = ("transaction_id",       "count"),
        total_volume_eur      = ("amount_eur",           "sum"),
        total_invested_eur    = ("micro_investment_eur", "sum"),
        unique_customers      = ("customer_id",          "nunique"),
        avg_transaction_value = ("amount_eur",           "mean"),
        top_category          = ("category",             lambda x: x.value_counts().index[0]),
    ).reset_index()

    summary["total_volume_eur"]      = summary["total_volume_eur"].round(2)
    summary["total_invested_eur"]    = summary["total_invested_eur"].round(4)
    summary["avg_transaction_value"] = summary["avg_transaction_value"].round(2)

    log("transform_daily_summary", "SUCCESS", "Daily summary built", len(summary))
    return summary

# ══════════════════════════════════════════
# LOAD TASKS
# ══════════════════════════════════════════
def load_to_sqlite(tables: dict):
    log("load_to_db", "RUNNING", f"Loading {len(tables)} tables to SQLite...")
    conn = sqlite3.connect(DB_PATH)

    for table_name, df in tables.items():
        # Convert non-serialisable columns to string
        for col in df.columns:
            if df[col].dtype.name in ["category", "object"]:
                df[col] = df[col].astype(str)
            elif "datetime" in str(df[col].dtype):
                df[col] = df[col].astype(str)

        df.to_sql(table_name, conn, if_exists="replace", index=False)
        log("load_to_db", "SUCCESS", f"Table '{table_name}' loaded", len(df))

    conn.close()
    log("load_to_db", "SUCCESS", f"Database saved to {DB_PATH}")

# ══════════════════════════════════════════
# VALIDATE TASKS
# ══════════════════════════════════════════
def validate(tables: dict):
    log("validate", "RUNNING", "Running data quality checks...")
    conn   = sqlite3.connect(DB_PATH)
    passed = 0
    failed = 0

    checks = [
        ("SELECT COUNT(*) FROM dim_customers",                  10000, "10K customers loaded"),
        ("SELECT COUNT(*) FROM fact_transactions",              90000, "90K+ transactions loaded"),
        ("SELECT COUNT(*) FROM mart_kpis WHERE is_active=1",    7000,  "7K+ active customers"),
        ("SELECT COUNT(DISTINCT customer_id) FROM fact_transactions", 5000, "5K+ unique transacting customers"),
        ("SELECT COUNT(*) FROM dim_customers WHERE is_churned=1", 900, "900+ churned customers"),
    ]

    for sql, min_val, desc in checks:
        result = pd.read_sql(sql, conn).iloc[0, 0]
        if result >= min_val:
            log("validate", "SUCCESS", f"✓ {desc}: {result}")
            passed += 1
        else:
            log("validate", "FAILED", f"✗ {desc}: {result} (expected ≥{min_val})")
            failed += 1

    conn.close()
    log("validate", "SUCCESS" if failed == 0 else "FAILED",
        f"Validation complete — {passed} passed, {failed} failed")
    return failed == 0

# ══════════════════════════════════════════
# MAIN PIPELINE
# ══════════════════════════════════════════
def run_pipeline():
    print("\n" + "="*55)
    print("  🏦 NIKHIL BANK — ETL PIPELINE")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*55)

    # ── EXTRACT ──
    print("\n📥 EXTRACT PHASE")
    customers_raw    = extract_customers()
    transactions_raw = extract_transactions()
    investments_raw  = extract_investments()

    # ── TRANSFORM ──
    print("\n⚙️  TRANSFORM PHASE")
    customers_clean    = transform_customers(customers_raw)
    transactions_clean = transform_transactions(transactions_raw)
    kpis               = transform_kpis(customers_clean, transactions_clean, investments_raw)
    daily_summary      = transform_daily_summary(transactions_clean)

    # ── LOAD ──
    print("\n📤 LOAD PHASE")
    load_to_sqlite({
        "dim_customers"    : customers_clean,
        "fact_transactions": transactions_clean,
        "dim_investments"  : investments_raw,
        "mart_kpis"        : kpis,
        "agg_daily_summary": daily_summary,
    })

    # ── VALIDATE ──
    print("\n🔍 VALIDATION PHASE")
    validate({})

    # ── SAVE LOGS ──
    with open(LOG_PATH, "w") as f:
        json.dump(logs, f, indent=2)

    # ── SUMMARY ──
    print("\n" + "="*55)
    print("  ✅ PIPELINE COMPLETE!")
    print(f"  Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Database: {DB_PATH}")
    print(f"  Log:      {LOG_PATH}")
    print("="*55)

    # Quick stats
    conn = sqlite3.connect(DB_PATH)
    print("\n📊 Final Database Stats:")
    for tbl in ["dim_customers", "fact_transactions", "mart_kpis", "agg_daily_summary"]:
        count = pd.read_sql(f"SELECT COUNT(*) as n FROM {tbl}", conn).iloc[0,0]
        print(f"   {tbl:<25} : {count:>8,} rows")

    total_aum = pd.read_sql("SELECT SUM(portfolio_value) FROM mart_kpis", conn).iloc[0,0]
    total_inv = pd.read_sql("SELECT SUM(micro_investment_eur) FROM fact_transactions", conn).iloc[0,0]
    print(f"\n   💰 Total Micro-Investments : €{total_inv:,.2f}")
    print(f"   📈 Total AUM               : €{total_aum:,.2f}")
    conn.close()

if __name__ == "__main__":
    run_pipeline()
