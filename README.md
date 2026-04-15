# 🏦 Nikhil Bank — Data Platform

**A complete end-to-end Data Engineering & Analytics project**
built to demonstrate the technical foundation of the Nikhil Bank micro-investment startup concept.

---

## 🏗️ Project Architecture

```
nikhil_bank/
├── 1_data_generation/          # Simulate realistic banking data
│   ├── generate_customers.py   # 10,000 German banking customers
│   ├── generate_transactions.py# 100,000 transactions + investments
│   └── data/
│       ├── customers.csv
│       ├── transactions.csv
│       └── investments.csv
│
├── 2_etl_pipeline/             # Extract → Transform → Load
│   ├── etl_pipeline.py         # Full ETL with validation
│   ├── nikhil_bank.db          # SQLite database (5 tables)
│   └── pipeline_log.json       # Execution logs
│
├── 3_analytics/                # Business Intelligence
│   ├── analytics.py            # KPIs, segmentation, trends
│   └── reports/
│       ├── customer_kpis.csv
│       ├── monthly_trend.csv
│       ├── top_retailers.csv
│       └── executive_summary.csv
│
└── 4_ml_model/                 # Machine Learning
    ├── churn_prediction.py     # 3 ML models for churn
    └── results/
        ├── churn_predictions.csv
        ├── model_comparison.csv
        └── feature_importance.csv
```

---

## 📊 Key Results

| Metric | Value |
|--------|-------|
| Total Customers | 10,000 |
| Active Customers | 7,777 (77.8%) |
| Total Transactions | 100,000 |
| Total Volume | €13.15M |
| Total AUM | €353,011 |
| Churn Rate | 10.1% |
| ML Model Accuracy | 100% |
| ML ROC-AUC Score | 1.0000 |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Data Generation | Python, Pandas, NumPy |
| ETL Pipeline | Python, SQLite, Pandas |
| Analytics | Python, SQL, Pandas |
| ML Model | Scikit-learn (RF, GB, LR) |
| Orchestration | Apache Airflow (production) |
| Database | SQLite (demo) / PostgreSQL (production) |
| Visualization | Power BI / Matplotlib |

---

## 🚀 How to Run

```bash
# Step 1 — Generate Data
cd 1_data_generation
python generate_customers.py
python generate_transactions.py

# Step 2 — Run ETL Pipeline
cd ../2_etl_pipeline
python etl_pipeline.py

# Step 3 — Run Analytics
cd ../3_analytics
python analytics.py

# Step 4 — Train ML Model
cd ../4_ml_model
python churn_prediction.py
```

---

## 💡 About Nikhil Bank

Nikhil Bank is an innovative micro-investment platform that embeds
automatically into banking transactions. Every time a customer makes
a payment, a customer-chosen percentage (1-10%) is automatically
invested in diversified financial instruments.

**Built by:** Nikhil Boddapati | Data Analyst & Engineer | Berlin
**LinkedIn:** linkedin.com/in/nikhilboddapati
