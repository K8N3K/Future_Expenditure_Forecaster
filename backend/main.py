from contextlib import asynccontextmanager
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field, ValidationError

from backend.database import initialize_database, list_expenses, save_expense
from backend.forecasting.preprocessing import generate_csv
from backend.forecasting.forecasting import forecast_expenditure

import pandas as pd
from backend.forecasting.forecasting import forecast_series


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
MAX_RECEIPT_BYTES = 5 * 1024 * 1024
MAX_RECEIPT_PIXELS = 25_000_000


class ReceiptAmount(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)


class Expense(ReceiptAmount):
    spent_on: date
    category: Literal[
        "Food",
        "Groceries",
        "Transport",
        "Housing",
        "Entertainment",
        "Total",
        "Other",
    ]


def predict_receipt_amount(image: Image.Image) -> Decimal | str | float | int:
    """
    Call your receipt model with the decoded RGB image here.
    Return the final numeric amount, for example Decimal("149.50").
    """
    raise NotImplementedError("Connect your receipt model here.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="Future Expenditure Forecaster", lifespan=lifespan)


@app.get("/", response_class=FileResponse)
def show_homepage():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/style.css", response_class=FileResponse)
def show_stylesheet():
    return FileResponse(FRONTEND_DIR / "style.css", media_type="text/css")


@app.get("/health")
def check_health():
    return {"status": "ok"}


@app.post("/receipts/extract", response_model=ReceiptAmount)
def extract_receipt(receipt: UploadFile = File(...)):
    data = receipt.file.read(MAX_RECEIPT_BYTES + 1)

    if not data:
        raise HTTPException(status_code=422, detail="Choose a receipt photo.")

    if len(data) > MAX_RECEIPT_BYTES:
        raise HTTPException(status_code=413, detail="Choose a JPEG of 5 MB or less.")

    try:
        with Image.open(BytesIO(data), formats=["JPEG"]) as source:
            if source.width * source.height > MAX_RECEIPT_PIXELS:
                raise HTTPException(
                    status_code=422,
                    detail="Choose a photo of 25 megapixels or less.",
                )

            image = source.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(
            status_code=422,
            detail="Choose a readable JPEG receipt photo.",
        ) from exc

    with image:
        try:
            predicted_amount = predict_receipt_amount(image)
        except NotImplementedError as exc:
            raise HTTPException(
                status_code=503,
                detail="The receipt model has not been connected yet.",
            ) from exc

    try:
        return ReceiptAmount(amount=predicted_amount)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail="Could not extract a valid amount. Enter the amount manually.",
        ) from exc


@app.get("/expenses")
def get_expenses():
    return list_expenses()


@app.post("/expenses", status_code=201)
def receive_expense(expense: Expense):
    expense_id = save_expense(
        spent_on=expense.spent_on,
        amount=expense.amount,
        category=expense.category,
    )
    return {
        "id": expense_id,
        "message": "Expense saved",
        "expense": expense,
    }

@app.post("/expenses", status_code=201)
def receive_expense(expense: Expense):

    expense_id = save_expense(
        spent_on=expense.spent_on,
        amount=expense.amount,
        category=expense.category,
    )

    generate_csv()

    return {
        "id": expense_id,
        "message": "Expense saved",
        "expense": expense,
    }

class ForecastRequest(BaseModel):
    period: Literal["monthly", "weekly"]
    totals_paise: dict[date, int]


@app.post("/forecast")
def get_forecast(request: ForecastRequest):
    monthly = request.period == "monthly"

    today = pd.Timestamp.now(tz="Asia/Kolkata").date()
    cutoff = (
        today.replace(day=1)
        if monthly
        else today - pd.Timedelta(days=today.weekday())
    )

    completed_totals = {}
    
    for start, paise in request.totals_paise.items():
        valid_start = start.day == 1 if monthly else start.weekday() == 0

        if not valid_start or paise < 0:
            raise HTTPException(422, "Invalid period start or spending total.")

        if start < cutoff:
            completed_totals[start] = paise / 100

    # One observation per recorded, completed period, oldest first.
    train = pd.Series(
        [completed_totals[start] for start in sorted(completed_totals)],
        dtype=float,
    )

    return {
        "period": request.period,
        "completed_periods": len(train),
        "prediction": forecast_series(train),
    }