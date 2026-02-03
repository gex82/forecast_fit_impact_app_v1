# Forecast Fit & Impact Dashboard

Local-first Flask app for forecast accuracy, financial impact, and execution speed analysis.

## Quick Start

1. Create a virtual environment and install dependencies:

```bash
cd app_forecast_dashboard
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

2. Generate synthetic data:

```bash
python scripts/generate_synth_data.py --out data/synth --seed 42
```

3. Run the app:

```bash
python app.py
```

Open `http://127.0.0.1:5003`.

## Data Upload

Upload a workbook (preferred) or drop CSVs into `data/uploads/`. The app expects table names to match the data contract.

See `docs/data_contract.md` for full schema details.
