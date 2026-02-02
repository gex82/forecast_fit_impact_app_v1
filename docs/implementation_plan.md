# Forecast Dashboard App - Implementation Plan

## Overview

Build a **local-first Flask web app** (`app_forecast_dashboard`) that professionalizes and automates supply chain forecasting assessment. The app mirrors the look & feel of `app3_exec_dashboard_buffer` (Accenture-inspired dark theme, same CSS tokens, nav patterns, card system, Chart.js defaults).

> [!IMPORTANT]
> **Branding**: This will be used with multiple clients, so brand as **Accenture**, not YETI.

---

## Technical Architecture

### Stack
| Layer | Technology |
|-------|------------|
| Backend | Flask + Jinja2 |
| Data Processing | Polars (primary), Pandas fallback |
| Visualization | Chart.js 4.4.0 (CDN) |
| Icons | Font Awesome 6.5.1 (CDN) |
| Server | Local, port 5003 |

### Design System (from app3)
```css
:root {
  --accent-purple: #A100FF;
  --bg-primary: #0D0D0D;
  --bg-secondary: #1A1A1A;
  --bg-card: #1E1E1E;
  --text-primary: #FFFFFF;
  --text-secondary: #B3B3B3;
  --success: #00D26A;
  --warning: #FFB800;
  --error: #FF3366;
}
```

---

## Proposed Changes

### Project Structure

```
app_forecast_dashboard/
├─ app.py                         # Flask entry point
├─ src/
│  ├─ __init__.py
│  ├─ analytics/
│  │  ├─ __init__.py
│  │  ├─ fit_metrics.py          # WAPE, MAPE, Bias calculations
│  │  ├─ impact_calculator.py    # $ over/under forecast impact
│  │  ├─ speed_metrics.py        # Latency, SLA compliance
│  │  ├─ transition_metrics.py    # CN→MX analysis
│  │  ├─ fva_analyzer.py         # Forecast Value Add
│  │  └─ segmentation.py         # ABC/XYZ, lifecycle
│  ├─ utils/
│  │  ├─ __init__.py
│  │  ├─ data_loader.py          # CSV/Excel ingestion
│  │  ├─ data_validator.py       # Schema validation
│  │  ├─ config.py               # App configuration
│  │  └─ helpers.py              # Formatting, utilities
├─ templates/
│  ├─ base.html                  # Dark theme (from app3)
│  ├─ setup.html                 # P1: Data import & validation
│  ├─ fit_impact.html            # P1: Fit + Impact dashboard
│  ├─ speed.html                 # P1: Speed & S&OE dashboard
│  ├─ transition.html            # P1: Nearshoring transition
│  ├─ govern.html                # P2: Governance & scenarios
│  └─ about.html                 # Help modal/instructions
├─ static/
│  ├─ css/
│  │  └─ custom.css              # Any overrides
│  └─ js/
│     ├─ chart-config.js         # Chart.js defaults
│     └─ tooltips.js             # Help tooltips
├─ data/
│  ├─ synth/                     # Synthetic demo data
│  └─ README.md                  # Data contract
├─ scripts/
│  └─ generate_synth_data.py     # Synthetic data generator
├─ requirements.txt
└─ README.md
```

---

### Component Details

#### 1. Data Ingestion & Setup Page (P1)

##### [NEW] [setup.html](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/templates/setup.html)

**Features:**
- **Upload widget**: Accept CSV files or Excel workbook matching fact/dim schema
- **Data validator**: Check required tables, validate columns/types, show friendly errors
- **"Load Synthetic Data" button**: Populate demo data for demonstrations
- **Data dictionary table**: Display field definitions with hover tooltips

**Required Tables (from workbook):**
| Table | Type | Purpose |
|-------|------|---------|
| `FACT_ACTUALS` | Fact | Historical demand/sales |
| `FACT_FORECASTS` | Fact | Forecast values by horizon |
| `FACT_INVENTORY` | Fact | Inventory positions |
| `FACT_EXCEPTIONS` | Fact | Exception queue for S&OE |
| `DIM_PRODUCT` | Dim | SKU/product attributes |
| `DIM_LOCATION` | Dim | Plant/DC/market info |
| `DIM_TIME` | Dim | Calendar/fiscal periods |
| `DIM_SEGMENT` | Dim | ABC/XYZ classifications |

---

#### 2. Fit & Impact Dashboard (P1)

##### [NEW] [fit_impact.html](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/templates/fit_impact.html)

**KPI Cards:**
- Forecast Accuracy (WAPE/MAPE)
- Forecast Bias
- Impact Cost ($ over-forecast & under-forecast)
- Value Potential ($ unlocked if targets achieved)

**Filters:**
| Filter | Values |
|--------|--------|
| Segment | ABC/XYZ + lifecycle |
| Category | Drinkware, Coolers, Equipment, etc. |
| Market/Region | US, CA, EMEA, APAC |
| Time Horizon | 1-4 weeks, 5-12 weeks, 13-26 weeks |

**Charts:**
1. **Actual vs Forecast** - Line chart
2. **Error by Category/Segment** - Bar chart
3. **Impact Cost by Category** - Waterfall/bar
4. **FVA Contribution** - Stacked bar (if override logs present)
5. **Reconciliation Leakage** - Top-down vs bottom-up variance

**Table:** Top-N SKU/region metrics with sorting and CSV export

---

#### 3. Speed & S&OE Dashboard (P1)

##### [NEW] [speed.html](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/templates/speed.html)

**KPI Cards:**
- Signal Latency (avg time from demand change to detection)
- Decision Latency
- Execution Latency
- SLA Compliance (% exceptions resolved on time)

**Filters:**
| Filter | Values |
|--------|--------|
| Exception Type | Stockout risk, spike, inbound delay |
| Channel | DTC, Wholesale, Marketplace |
| Scope | 0-4 weeks, 4-8 weeks, 8+ weeks |

**Charts:**
1. **Latency Funnel** - Signal → Decision → Execution per exception type
2. **Exception Volume Trend** - Line/bar by week
3. **Action ROI Scatter** - Cost vs prevented stockout/excess
4. **ABC/XYZ CoV vs WAPE Scatter** - Speed-eligible SKU identification

**Table:** Exception queue (date, SKU, signal, action, owner, status, resolution time)

---

#### 4. Transition Dashboard (P1)

##### [NEW] [transition.html](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/templates/transition.html)

**KPI Cards:**
- Pre vs Post China Dependence (%)
- Lead Time Reduction Achieved
- Transition Cost Impact ($)
- Projected Service & Inventory Improvement

**Filters:**
| Filter | Values |
|--------|--------|
| Cohort | Pre-transition, Post-transition |
| Scenario | Shock, Stable, Transition shift |
| Transition Status | Not started, In progress, Completed |

**Charts:**
1. **Lead Time Distribution** - Before vs after
2. **Forecast Fit by Cohort** - Bar/bullet
3. **Opportunity Sizing Waterfall** - Service improvement & cost reduction
4. **Value Potential Bar** - Baseline vs improved forecasting vs speed layer

---

#### 5. Governance & Scenario Library (P2)

##### [NEW] [govern.html](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/templates/govern.html)

**Features:**
- RACI & Cadence tables
- Data Request Tracker form
- Assumption Log form
- Scenario library (save/recall assumption sets)
- Export menu: Fit/Impact, Speed/S&OE, FVA summaries
- Optional: Evidence Pack generator (PDF/deck)

---

#### 6. Analytics Modules

##### [NEW] [fit_metrics.py](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/src/analytics/fit_metrics.py)

```python
def calculate_wape(actuals: pl.DataFrame, forecasts: pl.DataFrame) -> float:
    """Weighted Absolute Percentage Error"""

def calculate_mape(actuals: pl.DataFrame, forecasts: pl.DataFrame) -> float:
    """Mean Absolute Percentage Error"""

def calculate_bias(actuals: pl.DataFrame, forecasts: pl.DataFrame) -> float:
    """Forecast Bias (positive = over-forecast)"""
```

##### [NEW] [impact_calculator.py](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/src/analytics/impact_calculator.py)

```python
def calculate_over_forecast_cost(df: pl.DataFrame, unit_cost: float) -> float:
    """$ impact of over-forecasting (inventory carry, markdown)"""

def calculate_under_forecast_cost(df: pl.DataFrame, margin: float) -> float:
    """$ impact of under-forecasting (lost sales, expedites)"""

def calculate_value_potential(current: dict, target: dict) -> float:
    """$ opportunity if targets achieved"""
```

##### [NEW] [speed_metrics.py](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/src/analytics/speed_metrics.py)

```python
def calculate_signal_latency(exceptions: pl.DataFrame) -> float:
    """Avg days from demand signal to exception creation"""

def calculate_decision_latency(exceptions: pl.DataFrame) -> float:
    """Avg days from exception to decision"""

def calculate_sla_compliance(exceptions: pl.DataFrame, sla_days: int) -> float:
    """% exceptions resolved within SLA"""
```

---

#### 7. Data Utilities

##### [NEW] [data_validator.py](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/src/utils/data_validator.py)

**Schema contract (example):**
```python
SCHEMA_CONTRACT = {
    "FACT_ACTUALS": {
        "required_columns": ["date", "sku_id", "location_id", "quantity"],
        "column_types": {"date": pl.Date, "sku_id": pl.Utf8, "quantity": pl.Float64}
    },
    # ... more tables
}
```

**Validation functions:**
- `validate_table_presence(tables: list) -> dict`
- `validate_schema(df: pl.DataFrame, table_name: str) -> dict`
- `get_validation_report() -> dict`

---

#### 8. Synthetic Data Generator

##### [NEW] [generate_synth_data.py](file:///c:/Users/ely.x.colon/OneDrive%20-%20Accenture/Desktop/Forecast_Fit_Impact_App_v1/app_forecast_dashboard/scripts/generate_synth_data.py)

**Data generation specs:**
- 100+ SKUs across categories (Drinkware, Coolers, Equipment)
- 5 markets (US-East, US-West, CA, EMEA, APAC)
- 52 weeks of history
- ABC/XYZ distribution (A=20%, B=30%, C=50%)
- Exception types with realistic latency patterns
- Transition cohorts (China vs Mexico sourcing)

---

## Verification Plan

### Automated Tests

Since this is a new project, testing will primarily focus on:

**1. Unit Tests (to be created)**
```bash
cd app_forecast_dashboard
python -m pytest tests/ -v
```

Tests to create:
- `tests/test_fit_metrics.py` - Verify WAPE, MAPE, Bias calculations
- `tests/test_impact_calculator.py` - Verify cost calculations
- `tests/test_data_validator.py` - Verify schema validation

**2. App Startup Test**
```bash
cd app_forecast_dashboard
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/generate_synth_data.py --out data/synth --seed 42
python app.py
```
Verify: App starts without errors on http://127.0.0.1:5003

### Manual Verification

**Setup Page:**
1. Navigate to Setup page
2. Click "Load Synthetic Data" → should show success message
3. Data dictionary table should populate
4. Check hover tooltips appear on field names

**Fit & Impact Dashboard:**
1. Navigate to Fit & Impact
2. Verify KPI cards show values (not "--" or errors)
3. Toggle filters → charts should update
4. Click "Export CSV" → file downloads

**Speed Dashboard:**
1. Navigate to Speed & S&OE
2. Verify latency funnel chart renders
3. Exception queue table should have rows
4. Sort by resolution time → rows reorder

**Transition Dashboard:**
1. Navigate to Transition
2. Toggle Pre/Post cohort filter → values change
3. Lead time distribution chart updates

**Demo Walkthrough (from README):**
1. Find a red/warning exposure (e.g., high under-forecast impact)
2. Identify high-latency exception in Speed dashboard
3. See improvement signal in Transition after toggling cohort

---

## Implementation Phases

### Phase 1: Core Infrastructure (Days 1-2)
- [ ] Set up project structure
- [ ] Copy base.html and CSS from app3
- [ ] Create data loader and validator
- [ ] Implement synthetic data generator
- [ ] Create Setup page with upload widget

### Phase 2: Fit & Impact Dashboard (Days 3-4)
- [ ] Implement fit_metrics.py (WAPE, MAPE, Bias)
- [ ] Implement impact_calculator.py
- [ ] Create fit_impact.html with KPI cards
- [ ] Add charts: Actual vs Forecast, Error by Category
- [ ] Add filters and top-N table

### Phase 3: Speed & Transition Dashboards (Days 5-6)
- [ ] Implement speed_metrics.py
- [ ] Create speed.html with latency funnel
- [ ] Implement transition_metrics.py
- [ ] Create transition.html with cohort analysis

### Phase 4: Governance & Polish (Days 7-8)
- [ ] Create govern.html (P2)
- [ ] Add tooltips throughout
- [ ] Create About/Instructions modal
- [ ] Export functionality
- [ ] Documentation and README

---

## Dependencies

**requirements.txt:**
```
flask>=3.0.0
polars>=0.20.0
pandas>=2.0.0
openpyxl>=3.1.0
numpy>=1.24.0
python-dateutil>=2.8.0
```

---

## User Review Required

> [!CAUTION]
> **Data Schema Confirmation Needed**: The exact schema depends on the Excel workbook tabs. Please confirm or provide the workbook so I can extract precise column names and types.

> [!IMPORTANT]
> **Scope Clarification**: Please confirm priority:
> 1. Should P2 (Governance) be fully implemented, or just placeholder pages?
> 2. Is the "Evidence Pack" PDF generator required for v1?
> 3. Any specific chart types or layouts preferred?
