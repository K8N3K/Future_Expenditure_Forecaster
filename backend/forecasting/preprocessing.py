import pandas as pd
from pathlib import Path
from backend.database import list_expenses

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

CATEGORIES = [
    "Food",
    "Groceries",
    "Transport",
    "Housing",
    "Entertainment",
    "Other",
]

def generate_csv():

    expenses = list_expenses()

    df = pd.DataFrame(
        expenses,
        columns=["id", "spent_on", "amount_paise", "category"]
    )

    df["spent_on"] = pd.to_datetime(df["spent_on"])

    df["amount_paise"] = pd.to_numeric(df["amount_paise"])

    df["category"] = df["category"].replace(
        {"Total": "Other"}
    )

    df = df.set_index("spent_on")

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    def aggregate(frequency, filename):

        grouped = (
            df.groupby([
                pd.Grouper(
                    freq=frequency,
                    closed="left",
                    label="left"
                ),
                "category"
            ])
            ["amount_paise"]
            .sum()
            .unstack(fill_value=0)
            .reindex(columns=CATEGORIES, fill_value=0)
        )

        if not grouped.empty:
            grouped = grouped.asfreq(frequency, fill_value=0)

        grouped["Total"] = grouped.sum(axis=1)

        grouped = grouped / 100

        grouped.index.name = "Date"

        grouped.to_csv(DATA_DIR / filename, float_format="%.2f")

    aggregate("MS", "monthly_expenses.csv")
    aggregate("W-MON", "weekly_expenses.csv")