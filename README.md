# Suspicious Vendor Payment Detector

A Streamlit-based accounts payable fraud detection tool that combines deterministic rule scoring with ML anomaly detection to surface suspicious vendor payments.

## Features

- **AP Fraud Rules** — duplicate invoices, split payments, round amounts, weekend payments, missing invoices, high velocity
- **Vendor Identity Rules** — fuzzy vendor name matching (edit distance), new vendor large payments, sequential invoice numbers across vendors
- **ML Anomaly Detection** — Isolation Forest trained on payment features (no labels required)
- **Weighted Scoring** — `final = 0.6 × rule + 0.4 × ML`, capped 0–100
- **Risk Tiers** — Critical (80+), High (60–79), Medium (30–59), Low (0–29)
- **Analyst Review Workflow** — escalate, mark reviewed, or clear payments with persistent notes
- **Color-Coded Excel Export** — downloadable report with tier-based row highlighting

## Workflow

| Page | Purpose |
|------|---------|
| 1 Upload | Load CSV; auto-detects standard format or shows column mapper |
| 2 Score | Run the detection pipeline |
| 3 Review | Investigate flagged payments and record decisions |
| 4 Analytics | Visualize risk distributions, department breakdowns, vendor velocity, fuzzy pairs |
| 5 Export | Download Excel report with filters |

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

Upload `data/sample_vendor_payments.csv` to see the full pipeline in action.

## Input Format

The expected CSV columns are:

| Column | Required | Description |
|--------|----------|-------------|
| date | Yes | Payment date (YYYY-MM-DD or parseable) |
| vendor_name | Yes | Vendor name |
| amount | Yes | Payment amount |
| invoice_number | No | Invoice reference |
| department | No | Paying department |
| approver | No | Approver name |
| payment_method | No | Wire, ACH, Check, etc. |

Non-standard column names are handled via the column mapper on the Upload page.

## Detection Rules

| Rule | Score | Trigger |
|------|-------|---------|
| Duplicate invoice | +40 | Same vendor + invoice number appears more than once |
| Near-duplicate | +25 | Same vendor, amount within 5%, within 7 days |
| Split payment | +35 | Multiple same-day payments to vendor totaling ≥ $5,000 |
| Round amount | +10 | Amount divisible by 100 |
| New vendor large | +25 | Vendor appears once in dataset with amount > $10,000 |
| High velocity | +20 | Vendor has more than 5 payments in dataset |
| Weekend payment | +15 | Payment on Saturday or Sunday |
| Missing invoice | +10 | No invoice number provided |
| Fuzzy vendor name | +30 | Vendor name within edit distance 2 of another vendor |
| Sequential invoices | +20 | Different vendors share consecutive numeric invoice numbers |

## Tech Stack

- Python 3.10+
- Streamlit — multi-page dashboard
- pandas — data processing
- scikit-learn — Isolation Forest anomaly detection
- plotly — interactive charts
- openpyxl — Excel export
- SQLite — persistent storage

## Tests

```bash
python -m pytest tests/ -v
```

66 tests covering fuzzy matching, ingestion, rules, and scoring.
