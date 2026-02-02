# Forecast Dashboard App - Task Tracker

## Overview
Build `app_forecast_dashboard` - a Flask web app for supply chain forecasting assessment.

---

## Phase 1: Core Infrastructure

- [ ] Project scaffolding
  - [ ] Create folder structure (`app_forecast_dashboard/`)
  - [ ] Initialize `app.py` with Flask routes
  - [ ] Create `requirements.txt`
  - [ ] Set up virtual environment

- [ ] Template System
  - [ ] Copy `base.html` from app3 (Accenture dark theme)
  - [ ] Adapt navigation for forecast dashboard pages
  - [ ] Verify Chart.js and Font Awesome CDN links

- [ ] Data Layer
  - [ ] Create `src/utils/data_loader.py` (CSV/Excel ingestion)
  - [ ] Create `src/utils/data_validator.py` (schema validation)
  - [ ] Define `src/utils/config.py` (table schemas, paths)
  - [ ] Create `data/README.md` (data contract documentation)

- [ ] Synthetic Data
  - [ ] Create `scripts/generate_synth_data.py`
  - [ ] Generate FACT_ACTUALS, FACT_FORECASTS, FACT_INVENTORY
  - [ ] Generate FACT_EXCEPTIONS for S&OE
  - [ ] Generate DIM tables (Product, Location, Time, Segment)
  - [ ] Test data loads successfully

- [ ] Setup Page (P1)
  - [ ] Create `templates/setup.html`
  - [ ] Implement file upload widget
  - [ ] Add "Load Synthetic Data" button
  - [ ] Display data dictionary table
  - [ ] Add hover tooltips for fields

---

## Phase 2: Fit & Impact Dashboard (P1)

- [ ] Analytics: Fit Metrics
  - [ ] Implement WAPE calculation
  - [ ] Implement MAPE calculation
  - [ ] Implement Bias calculation
  - [ ] Create segmentation by ABC/XYZ

- [ ] Analytics: Impact Calculator
  - [ ] Implement over-forecast cost
  - [ ] Implement under-forecast cost
  - [ ] Implement value potential model

- [ ] Dashboard Template
  - [ ] Create `templates/fit_impact.html`
  - [ ] KPI cards (WAPE, Bias, Impact $, Value Potential)
  - [ ] Actual vs Forecast line chart
  - [ ] Error by Category bar chart
  - [ ] Impact cost waterfall
  - [ ] FVA contribution stacked bar
  - [ ] Top-N table with CSV export

- [ ] Filters
  - [ ] Segment filter (ABC/XYZ)
  - [ ] Category filter
  - [ ] Market/Region filter
  - [ ] Time horizon filter

---

## Phase 3: Speed & Transition Dashboards (P1)

- [ ] Speed Analytics
  - [ ] Signal latency calculation
  - [ ] Decision latency calculation
  - [ ] Execution latency calculation
  - [ ] SLA compliance %

- [ ] Speed Dashboard
  - [ ] Create `templates/speed.html`
  - [ ] KPI cards (latencies, SLA %)
  - [ ] Latency funnel chart
  - [ ] Exception volume trend
  - [ ] Action ROI scatter
  - [ ] CoV vs WAPE scatter
  - [ ] Exception queue table

- [ ] Transition Analytics
  - [ ] Pre/post China dependence %
  - [ ] Lead time reduction
  - [ ] Transition cost impact
  - [ ] Service improvement projection

- [ ] Transition Dashboard
  - [ ] Create `templates/transition.html`
  - [ ] KPI cards
  - [ ] Lead time distribution chart
  - [ ] Forecast fit by cohort bar
  - [ ] Opportunity sizing waterfall
  - [ ] Value potential comparison bar

---

## Phase 4: Governance & Polish (P2)

- [ ] Governance Page
  - [ ] Create `templates/govern.html`
  - [ ] RACI & Cadence tables
  - [ ] Data Request Tracker form
  - [ ] Assumption Log form
  - [ ] Scenario library (save/recall)

- [ ] Export Functionality
  - [ ] Export Fit/Impact summary (CSV/JSON)
  - [ ] Export Speed/S&OE summary
  - [ ] Export FVA summary
  - [ ] Optional: Evidence Pack PDF

- [ ] UX Enhancements
  - [ ] Add tooltips to all filters
  - [ ] Add tooltips to KPI cards
  - [ ] Create About/Instructions modal
  - [ ] Empty state messages
  - [ ] Loading states

- [ ] Documentation
  - [ ] Complete README.md
  - [ ] Demo walkthrough section
  - [ ] Data contract in data/README.md

---

## Phase 5: Testing & Validation

- [ ] Unit Tests
  - [ ] test_fit_metrics.py
  - [ ] test_impact_calculator.py
  - [ ] test_speed_metrics.py
  - [ ] test_data_validator.py

- [ ] Integration Tests
  - [ ] App startup test
  - [ ] Route access tests
  - [ ] Data loading tests

- [ ] Manual Validation
  - [ ] Demo walkthrough verification
  - [ ] Cross-browser testing
  - [ ] Error handling verification

---

## Backlog / Future Enhancements

- [ ] Multi-user session support
- [ ] Database persistence (SQLite)
- [ ] Advanced FVA override log analysis
- [ ] Scenario comparison side-by-side
- [ ] PDF report generation
- [ ] Email export capability
