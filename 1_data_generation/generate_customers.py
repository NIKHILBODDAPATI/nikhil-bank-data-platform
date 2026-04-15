"""
Nikhil Bank — Customer Data Generator
Generates 10,000 realistic German banking customers
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os

random.seed(42)
np.random.seed(42)

# ── German first & last names ──
FIRST_NAMES = [
    "Luca", "Noah", "Finn", "Leon", "Ben", "Elias", "Paul", "Jonas", "Felix", "Luis",
    "Emma", "Mia", "Hannah", "Sofia", "Anna", "Lea", "Lena", "Laura", "Sarah", "Julia",
    "Maximilian", "Alexander", "Sebastian", "Lukas", "Tim", "Jan", "Nico", "Tom", "Erik", "Nils",
    "Marie", "Leonie", "Lara", "Nina", "Lisa", "Maria", "Katharina", "Sandra", "Jana", "Tina",
    "Ahmed", "Mohammed", "Yusuf", "Ali", "Omar", "Fatima", "Aisha", "Zara", "Priya", "Nikhil"
]

LAST_NAMES = [
    "Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker",
    "Schulz", "Hoffmann", "Schäfer", "Koch", "Bauer", "Richter", "Klein", "Wolf",
    "Schröder", "Neumann", "Schwarz", "Zimmermann", "Braun", "Krüger", "Hofmann",
    "Hartmann", "Lange", "Schmitt", "Werner", "Schmitz", "Krause", "Meier",
    "Khan", "Ali", "Ahmed", "Yilmaz", "Boddapati", "Patel", "Singh", "Kumar"
]

CITIES = [
    ("Berlin", "10115"), ("Munich", "80331"), ("Hamburg", "20095"),
    ("Frankfurt", "60311"), ("Cologne", "50667"), ("Stuttgart", "70173"),
    ("Düsseldorf", "40213"), ("Leipzig", "04109"), ("Dortmund", "44135"),
    ("Essen", "45127"), ("Bremen", "28195"), ("Dresden", "01067"),
    ("Hanover", "30159"), ("Nuremberg", "90403"), ("Duisburg", "47051")
]

BANKS = [
    "Deutsche Bank", "Commerzbank", "Sparkasse", "Volksbank",
    "N26", "Revolut", "ING", "DKB", "Comdirect"
]

OCCUPATIONS = [
    "Software Engineer", "Data Analyst", "Teacher", "Nurse", "Doctor",
    "Marketing Manager", "Sales Representative", "Student", "Freelancer",
    "Accountant", "Engineer", "Designer", "Consultant", "Project Manager",
    "Retail Worker", "Driver", "Chef", "Lawyer", "Architect", "Researcher"
]

def generate_customers(n=10000):
    print(f"🏦 Generating {n} Nikhil Bank customers...")

    customers = []
    join_start = datetime(2024, 1, 1)
    join_end   = datetime(2025, 4, 1)

    for i in range(n):
        cid       = f"NB{str(i+1).zfill(6)}"
        fname     = random.choice(FIRST_NAMES)
        lname     = random.choice(LAST_NAMES)
        age       = int(np.random.normal(35, 12))
        age       = max(18, min(75, age))
        city, zip_= random.choice(CITIES)
        bank      = random.choice(BANKS)
        occ       = random.choice(OCCUPATIONS)

        # Income correlated with age & occupation
        base_income = np.random.normal(3500, 1200)
        if occ in ["Doctor", "Lawyer", "Software Engineer", "Architect"]:
            base_income *= 1.8
        elif occ in ["Student", "Retail Worker"]:
            base_income *= 0.5
        monthly_income = max(800, round(base_income, 2))

        # Deduction rate — customer chosen (1-10%)
        deduction_weights = [0.25, 0.30, 0.20, 0.10, 0.06, 0.04, 0.02, 0.01, 0.01, 0.01]
        deduction_rate    = random.choices(range(1, 11), weights=deduction_weights)[0]

        # Join date
        days_range = (join_end - join_start).days
        join_date  = join_start + timedelta(days=random.randint(0, days_range))

        # Status
        status_weights = [0.78, 0.12, 0.10]
        status = random.choices(["Active", "Paused", "Churned"], weights=status_weights)[0]

        # Risk profile
        risk = random.choices(
            ["Conservative", "Balanced", "Growth"],
            weights=[0.40, 0.40, 0.20]
        )[0]

        # Credit score
        credit_score = int(np.random.normal(720, 80))
        credit_score = max(300, min(850, credit_score))

        customers.append({
            "customer_id"       : cid,
            "first_name"        : fname,
            "last_name"         : lname,
            "full_name"         : f"{fname} {lname}",
            "age"               : age,
            "city"              : city,
            "zip_code"          : zip_,
            "bank_partner"      : bank,
            "occupation"        : occ,
            "monthly_income_eur": monthly_income,
            "deduction_rate_pct": deduction_rate,
            "risk_profile"      : risk,
            "join_date"         : join_date.strftime("%Y-%m-%d"),
            "status"            : status,
            "credit_score"      : credit_score,
            "email"             : f"{fname.lower()}.{lname.lower()}@gmail.com",
        })

        if (i + 1) % 2000 == 0:
            print(f"   ✅ {i+1} customers generated...")

    df = pd.DataFrame(customers)
    print(f"\n📊 Customer Summary:")
    print(f"   Total customers : {len(df)}")
    print(f"   Active          : {(df.status=='Active').sum()}")
    print(f"   Paused          : {(df.status=='Paused').sum()}")
    print(f"   Churned         : {(df.status=='Churned').sum()}")
    print(f"   Avg Income      : €{df.monthly_income_eur.mean():.2f}")
    print(f"   Avg Deduction   : {df.deduction_rate_pct.mean():.1f}%")
    print(f"   Top City        : {df.city.value_counts().index[0]}")
    return df

if __name__ == "__main__":
    out_dir = os.path.join(os.path.dirname(__file__), "data")
    os.makedirs(out_dir, exist_ok=True)

    df = generate_customers(10000)
    path = os.path.join(out_dir, "customers.csv")
    df.to_csv(path, index=False)
    print(f"\n✅ Saved to {path}")
    print(df.head(3).to_string())
