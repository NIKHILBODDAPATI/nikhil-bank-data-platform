"""
Nikhil Bank — Analytics & Reporting
Step 3: Business Intelligence Insights
"""

import pandas as pd
import numpy as np
import sqlite3
import os
import warnings
warnings.filterwarnings("ignore")

DB_PATH      = os.path.join(os.path.dirname(__file__), "../2_etl_pipeline/nikhil_bank.db")
REPORTS_DIR  = os.path.join(os.path.dirname(__file__), "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

def load(query):
    conn = sqlite3.connect(DB_PATH)
    df   = pd.read_sql(query, conn)
    conn.close()
    return df

def run_analytics():
    print("\n" + "="*55)
    print("  📊 NIKHIL BANK — ANALYTICS ENGINE")
    print("="*55)

    # ── 1. EXECUTIVE KPI SUMMARY ──
    print("\n1️⃣  Executive KPI Summary")
    kpis = load("SELECT * FROM mart_kpis")

    total_customers     = len(kpis)
    active_customers    = (kpis["is_active"] == 1).sum()
    churned_customers   = (kpis["is_churned"] == 1).sum()
    churn_rate          = churned_customers / total_customers * 100
    total_aum           = kpis["portfolio_value"].sum()
    total_invested      = kpis["total_invested_eur"].sum()
    total_returns       = kpis["investment_return_eur"].sum()
    avg_investment      = kpis[kpis["total_invested_eur"] > 0]["total_invested_eur"].mean()
    avg_engagement      = kpis["engagement_score"].mean()
    total_volume        = kpis["total_spent_eur"].sum()

    print(f"   Total Customers        : {total_customers:,}")
    print(f"   Active Customers       : {active_customers:,} ({active_customers/total_customers*100:.1f}%)")
    print(f"   Churned Customers      : {churned_customers:,} ({churn_rate:.1f}%)")
    print(f"   Total Transaction Vol  : €{total_volume:,.2f}")
    print(f"   Total Micro-Invested   : €{total_invested:,.2f}")
    print(f"   Total AUM              : €{total_aum:,.2f}")
    print(f"   Total Returns Paid     : €{total_returns:,.2f}")
    print(f"   Avg Investment/Customer: €{avg_investment:,.2f}")
    print(f"   Avg Engagement Score   : {avg_engagement:.1f}/100")

    # ── 2. REVENUE SIMULATION ──
    print("\n2️⃣  Revenue Simulation (Nikhil Bank)")
    mgmt_fee_rev    = total_aum * 0.0075
    premium_users   = int(active_customers * 0.15)
    premium_rev     = premium_users * 9.99 * 12
    partnership_rev = active_customers * 2.5
    interchange_rev = kpis["total_transactions"].sum() * 0.02
    total_revenue   = mgmt_fee_rev + premium_rev + partnership_rev + interchange_rev

    print(f"   AUM Management Fee (0.75%)  : €{mgmt_fee_rev:>12,.2f}")
    print(f"   Premium Subscriptions (15%) : €{premium_rev:>12,.2f}")
    print(f"   Banking Partnership Fees    : €{partnership_rev:>12,.2f}")
    print(f"   Interchange Fees            : €{interchange_rev:>12,.2f}")
    print(f"   ─────────────────────────────────────────")
    print(f"   TOTAL PROJECTED REVENUE     : €{total_revenue:>12,.2f}")

    # ── 3. CUSTOMER SEGMENTATION ──
    print("\n3️⃣  Customer Segmentation")
    seg = kpis.groupby("risk_profile").agg(
        customers     = ("customer_id",        "count"),
        avg_invested  = ("total_invested_eur", "mean"),
        avg_portfolio = ("portfolio_value",    "mean"),
        churn_rate    = ("is_churned",         "mean"),
    ).round(2)
    print(seg.to_string())

    # ── 4. TOP RETAILERS ANALYSIS ──
    print("\n4️⃣  Top 10 Retailers by Transaction Volume")
    tx = load("SELECT retailer, category, COUNT(*) as transactions, SUM(amount_eur) as volume, SUM(micro_investment_eur) as invested FROM fact_transactions GROUP BY retailer ORDER BY volume DESC LIMIT 10")
    tx["volume"]   = tx["volume"].round(2)
    tx["invested"] = tx["invested"].round(2)
    print(tx.to_string(index=False))

    # ── 5. MONTHLY TREND ──
    print("\n5️⃣  Monthly Investment Trend")
    monthly = load("""
        SELECT transaction_month,
               COUNT(*) as transactions,
               ROUND(SUM(amount_eur),2) as volume,
               ROUND(SUM(micro_investment_eur),2) as invested,
               COUNT(DISTINCT customer_id) as active_users
        FROM fact_transactions
        GROUP BY transaction_month
        ORDER BY transaction_month
        LIMIT 15
    """)
    print(monthly.to_string(index=False))

    # ── 6. CITY ANALYSIS ──
    print("\n6️⃣  Top Cities by Investment Volume")
    city = load("""
        SELECT city,
               COUNT(*) as transactions,
               ROUND(SUM(amount_eur),2) as volume,
               ROUND(SUM(micro_investment_eur),2) as invested
        FROM fact_transactions
        GROUP BY city
        ORDER BY invested DESC
        LIMIT 10
    """)
    print(city.to_string(index=False))

    # ── 7. DEDUCTION RATE ANALYSIS ──
    print("\n7️⃣  Investment by Deduction Rate")
    rates = kpis.groupby("deduction_rate_pct").agg(
        customers    = ("customer_id",        "count"),
        avg_invested = ("total_invested_eur", "mean"),
        total_aum    = ("portfolio_value",    "sum"),
    ).round(2)
    print(rates.to_string())

    # ── SAVE REPORTS ──
    print("\n💾 Saving reports...")
    kpis.to_csv(f"{REPORTS_DIR}/customer_kpis.csv", index=False)
    tx.to_csv(f"{REPORTS_DIR}/top_retailers.csv", index=False)
    monthly.to_csv(f"{REPORTS_DIR}/monthly_trend.csv", index=False)
    city.to_csv(f"{REPORTS_DIR}/city_analysis.csv", index=False)

    # KPI summary
    summary = {
        "total_customers"    : int(total_customers),
        "active_customers"   : int(active_customers),
        "churn_rate_pct"     : round(churn_rate, 2),
        "total_aum_eur"      : round(total_aum, 2),
        "total_invested_eur" : round(total_invested, 2),
        "total_returns_eur"  : round(total_returns, 2),
        "projected_revenue"  : round(total_revenue, 2),
        "avg_engagement"     : round(avg_engagement, 1),
    }
    pd.DataFrame([summary]).to_csv(f"{REPORTS_DIR}/executive_summary.csv", index=False)

    print(f"   ✅ Reports saved to {REPORTS_DIR}/")
    print("\n✅ Step 3 Complete — Analytics done!")
    return summary

if __name__ == "__main__":
    run_analytics()
