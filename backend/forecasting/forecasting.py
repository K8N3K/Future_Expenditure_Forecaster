import pandas as pd
from pathlib import Path
from statsmodels.tsa.holtwinters import SimpleExpSmoothing


DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def forecast_expenditure(period="monthly", category="Total"):

    if period == "monthly":
        file_path = DATA_DIR / "monthly_expenses.csv"

    elif period == "weekly":
        file_path = DATA_DIR / "weekly_expenses.csv"

    else:
        raise ValueError("Invalid forecasting period")

    df = pd.read_csv(file_path, parse_dates=["Date"])

    df = df.sort_values("Date")

    today = pd.Timestamp.now(tz="Asia/Kolkata").tz_localize(None).normalize()

    if period == "monthly":
        cutoff = today.replace(day=1)
    else:
        cutoff = today - pd.Timedelta(days=today.weekday())

    df = df[df["Date"] < cutoff]

    train = df[category]
    return forecast_series(train)


def forecast_series(train):
    if len(train) < 3:
        return None

    model = SimpleExpSmoothing(
        train,
        initialization_method="known",
        initial_level=train.mean(),
    )

    fitted_model = model.fit(
        smoothing_level=0.1,
        optimized=False
    )

    prediction = fitted_model.forecast(1).iloc[0]

    return round(float(prediction), 2)