# Future Expenditure Forecaster

Track purchases in Indian rupees and estimate weekly or monthly spending from your own expense history. Enter a purchase manually or upload a JPEG receipt to record its subtotal. The dashboard runs without an account and keeps your expense history in the browser.

<img width="959" height="449" alt="image" src="https://github.com/user-attachments/assets/604c813f-95f9-4252-9910-a8da45af27d2" />
<img width="954" height="443" alt="image" src="https://github.com/user-attachments/assets/60d313d3-0623-447d-a6d3-1a5bd9f37226" />
<img width="953" height="443" alt="image" src="https://github.com/user-attachments/assets/4efd7e3f-3f48-4983-9019-9c3d6a256708" />


## Run locally

You need Git, Python 3.11 or newer, and [uv](https://docs.astral.sh/uv/getting-started/installation/). The first sync installs the Python dependencies, including PyTorch. FastAPI serves the HTML and CSS directly.

```sh
git clone https://github.com/K8N3K/Future_Expenditure_Forecaster.git
cd Future_Expenditure_Forecaster
uv sync --locked
uv run python -m uvicorn backend.main:app --reload
```

Open the [dashboard](http://127.0.0.1:8000). The [health endpoint](http://127.0.0.1:8000/health) should return `{"status":"ok"}`. Manual entry, charts, and forecasting work independently of the receipt weights.

## Using the dashboard

- **Record a purchase.** Enter its date, amount, and category. Edit or delete saved purchases from expense history.
- **Explore a period.** Choose Week or Month to update the overview and forecast. Switch between horizontal bars and a pie chart to see the current period’s category breakdown. Select an earlier period in the summary to inspect its purchases and daily spending.
- **Read a receipt.** Choose a JPEG and its purchase date. A successful extraction saves the **subtotal** under **Other**. You can correct the amount or category in expense history.

## How the forecast works

The browser groups expenses by calendar month or Monday-starting week and sends one total per recorded period to FastAPI. Amounts travel as integer **paise** and predictions return in **rupees**.

The backend excludes the current period and future dates using the Asia/Kolkata calendar. With at least **three recorded, completed periods**, it sorts the observations by date and fits statsmodels’ simple exponential smoothing model. The initial level is the mean of the observations and the smoothing level is fixed at 0.1. The result is a one-period-ahead estimate. With less history, the API returns a null prediction and the number of completed periods.

An unrecorded week or month is skipped. If you only log occasional purchases, the estimate reflects that partial history. The model estimates a spending level without modeling trend or seasonality.

## Receipt model setup

The reader uses Donut’s CORD-v2 task to extract the `sub_total.subtotal_price` field. The repository tracks the processor, tokenizer, and model configuration. To enable receipt reading, copy the matching **model.safetensors** from the project’s exported receipt checkpoint into:

```text
models/receipt_extractor/model.safetensors
```

The backend loads the checkpoint from this directory on the first receipt request and caches it for that process. It accepts JPEGs up to **5 MiB** and **25 megapixels**. If it cannot identify a single clear subtotal, you can still enter the purchase manually.

## Data storage

| Action | Where the data goes |
| --- | --- |
| Add, edit, or delete a purchase in the dashboard | IndexedDB in the current browser, under the site’s origin. Clearing site data removes these entries. Another browser, port, or hostname has its own history. |
| Request a forecast | The browser sends period start dates and aggregate totals to the backend. |
| Read a receipt | FastAPI decodes the uploaded image in memory and returns an amount. The browser saves the dated expense. The receipt endpoint does not write the photo to disk. |
| Call the expense API directly | The backend reads and writes a separate SQLite database at `data/expenses.db`. Those rows are independent of the dashboard’s IndexedDB history. |

## Project structure

```text
backend/
  main.py                 FastAPI routes, request validation, and static frontend
  database.py             SQLite access for the expense API
  receipt_reader.py       Donut inference and subtotal parsing
  forecasting/
    forecasting.py        Exponential smoothing and CSV-based forecasting helpers
    preprocessing.py      Expense aggregation for CSV workflows
frontend/
  index.html              Dashboard, charts, and IndexedDB operations
  style.css               Responsive layout and light/dark themes
models/receipt_extractor/ Receipt checkpoint configuration and tokenizer
pyproject.toml            Python dependencies
uv.lock                   Locked dependency versions
```

## API quick reference

Start the server and open [interactive API documentation](http://127.0.0.1:8000/docs) to try the routes.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/health` | Check that the API is running |
| POST | `/forecast` | Forecast from weekly or monthly totals in paise |
| POST | `/receipts/extract` | Upload a JPEG in the multipart field `receipt` and extract its subtotal |
| GET | `/expenses` | List expenses in the server database |
| POST | `/expenses` | Save a dated expense to the server database |

For a quick forecast check, submit the following JSON to `POST /forecast`. Each month contains ₹1,000 of spending.

```json
{
  "period": "monthly",
  "totals_paise": {
    "2025-01-01": 100000,
    "2025-02-01": 100000,
    "2025-03-01": 100000
  }
}
```

Expected response:

```json
{"period": "monthly", "completed_periods": 3, "prediction": 1000.0}
```
