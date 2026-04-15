"""
Nikhil Bank — Transaction Data Generator
Generates 100,000 realistic transactions for German retailers
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os

random.seed(42)
np.random.seed(42)

RETAILERS = [
    # Grocery
    ("Rewe",          "Grocery",              15, 120),
    ("Edeka",         "Grocery",              12, 100),
    ("Lidl",          "Grocery",               8,  70),
    ("Aldi",          "Grocery",               6,  60),
    ("Penny",         "Grocery",               5,  50),
    ("Netto",         "Grocery",               5,  45),
    # Fashion
    ("Zara",          "Fashion",              30, 200),
    ("H&M",           "Fashion",              20, 150),
    ("C&A",           "Fashion",              15, 120),
    ("Primark",       "Fashion",              10,  80),
    # Electronics
    ("MediaMarkt",    "Electronics",          50, 800),
    ("Saturn",        "Electronics",          40, 600),
    ("Apple Store",   "Electronics",         100,2000),
    # Pharmacy
    ("dm",            "Pharmacy",             10,  80),
    ("Rossmann",      "Pharmacy",              8,  60),
    ("DocMorris",     "Pharmacy",             15, 120),
    # Food & Drink
    ("McDonald's",    "Food & Drink",          5,  25),
    ("Starbucks",     "Food & Drink",          4,  15),
    ("Subway",        "Food & Drink",          5,  18),
    ("Vapiano",       "Food & Drink",         12,  45),
    # Transport
    ("Deutsche Bahn", "Transport",            20, 300),
    ("BVG",           "Transport",             3,  10),
    ("Flixbus",       "Transport",            15, 120),
    # Fuel
    ("Aral",          "Fuel",                 40, 100),
    ("Shell",         "Fuel",                 35,  90),
    # Online
    ("Amazon",        "Online Shopping",      15, 500),
    ("Zalando",       "Online Shopping",      25, 300),
    ("Otto",          "Online Shopping",      20, 250),
    # Home
    ("IKEA",          "Home & Living",        30, 500),
    ("Bauhaus",       "Home & Living",        20, 400),
]

TX_TYPES = ["Debit Card", "Credit Card", "Contactless", "Online Transfer", "Direct Debit"]
TX_WEIGHTS = [0.35, 0.20, 0.30, 0.10, 0.05]

def generate_transactions(customers_df, n=100000):
    print(f"💳 Generating {n} transactions...")

    # Only active/paused customers transact
    active_customers = customers_df[customers_df["status"].isin(["Active", "Paused"])].copy()
    print(f"   Active customers for transactions: {len(active_customers)}")

    tx_start = datetime(2024, 1, 1)
    tx_end   = datetime(2025, 4, 1)
    days_range = (tx_end - tx_start).days

    transactions = []

    for i in range(n):
        # Pick random customer
        cust = active_customers.sample(1).iloc[0]
        cid  = cust["customer_id"]
        rate = cust["deduction_rate_pct"] / 100.0

        # Pick retailer
        retailer, category, min_amt, max_amt = random.choice(RETAILERS)

        # Transaction amount
        amount = round(random.uniform(min_amt, max_amt), 2)

        # Transaction date
        tx_date = tx_start + timedelta(
            days=random.randint(0, days_range),
            hours=random.randint(6, 22),
            minutes=random.randint(0, 59)
        )

        # Micro-investment deduction
        deduction = round(amount * rate, 4)

        # Transaction type
        tx_type = random.choices(TX_TYPES, weights=TX_WEIGHTS)[0]

        # Status
        tx_status = random.choices(
            ["Completed", "Completed", "Completed", "Pending", "Failed"],
            weights=[0.90, 0.03, 0.02, 0.03, 0.02]
        )[0]

        transactions.append({
            "transaction_id"      : f"TX{str(i+1).zfill(8)}",
            "customer_id"         : cid,
            "transaction_date"    : tx_date.strftime("%Y-%m-%d %H:%M:%S"),
            "transaction_month"   : tx_date.strftime("%Y-%m"),
            "retailer"            : retailer,
            "category"            : category,
            "amount_eur"          : amount,
            "deduction_rate_pct"  : cust["deduction_rate_pct"],
            "micro_investment_eur": deduction,
            "transaction_type"    : tx_type,
            "status"              : tx_status,
            "city"                : cust["city"],
            "bank_partner"        : cust["bank_partner"],
        })

        if (i + 1) % 20000 == 0:
            print(f"   ✅ {i+1} transactions generated...")

    df = pd.DataFrame(transactions)

    # Only completed transactions generate investment
    completed = df[df["status"] == "Completed"]

    print(f"\n📊 Transaction Summary:")
    print(f"   Total transactions      : {len(df)}")
    print(f"   Completed               : {(df.status=='Completed').sum()}")
    print(f"   Total volume            : €{df.amount_eur.sum():,.2f}")
    print(f"   Total micro-investments : €{completed.micro_investment_eur.sum():,.2f}")
    print(f"   Avg transaction value   : €{df.amount_eur.mean():.2f}")
    print(f"   Top retailer            : {df.retailer.value_counts().index[0]}")
    print(f"   Top category            : {df.category.value_counts().index[0]}")
    return df

def generate_investments(customers_df, transactions_df):
    """Generate monthly investment portfolio summary per customer"""
    print("\n📈 Generating investment portfolio data...")

    completed = transactions_df[transactions_df["status"] == "Completed"].copy()

    # Monthly investment per customer
    monthly = completed.groupby(["customer_id", "transaction_month"]).agg(
        total_invested=("micro_investment_eur", "sum"),
        num_transactions=("transaction_id", "count"),
        total_spent=("amount_eur", "sum")
    ).reset_index()

    # Add cumulative investment per customer
    monthly = monthly.sort_values(["customer_id", "transaction_month"])
    monthly["cumulative_invested"] = monthly.groupby("customer_id")["total_invested"].cumsum()

    # Simulate monthly return (6-12% annual = 0.5-1% monthly)
    monthly["monthly_return_rate"] = np.random.uniform(0.004, 0.010, len(monthly))
    monthly["investment_return_eur"] = round(monthly["cumulative_invested"] * monthly["monthly_return_rate"], 4)
    monthly["portfolio_value"] = round(monthly["cumulative_invested"] + monthly["investment_return_eur"], 4)

    # Merge with customer info
    monthly = monthly.merge(
        customers_df[["customer_id", "risk_profile", "deduction_rate_pct", "bank_partner", "city"]],
        on="customer_id", how="left"
    )

    print(f"   Monthly portfolio records : {len(monthly)}")
    print(f"   Total AUM                 : €{monthly.portfolio_value.sum():,.2f}")
    print(f"   Total returns paid        : €{monthly.investment_return_eur.sum():,.2f}")
    return monthly

if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(__file__), "data")
    cust_path = os.path.join(out_dir, "customers.csv")

    if not os.path.exists(cust_path):
        print("❌ customers.csv not found! Run generate_customers.py first.")
        exit(1)

    customers_df = pd.read_csv(cust_path)
    print(f"✅ Loaded {len(customers_df)} customers")

    tx_df = generate_transactions(customers_df, 100000)
    tx_path = os.path.join(out_dir, "transactions.csv")
    tx_df.to_csv(tx_path, index=False)
    print(f"\n✅ Transactions saved to {tx_path}")

    inv_df = generate_investments(customers_df, tx_df)
    inv_path = os.path.join(out_dir, "investments.csv")
    inv_df.to_csv(inv_path, index=False)
    print(f"✅ Investments saved to {inv_path}")

    print("\n🎉 Step 1 Complete! Data generation done.")
    print(f"   customers.csv    : {len(customers_df)} rows")
    print(f"   transactions.csv : {len(tx_df)} rows")
    print(f"   investments.csv  : {len(inv_df)} rows")
