# Forecast Dashboard - Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         User Browser                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐ │
│  │    Setup    │  │ Fit/Impact  │  │    Speed    │  │ Transition  │ │
│  │    Page     │  │  Dashboard  │  │  Dashboard  │  │  Dashboard  │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘ │
└────────────────────────────┬────────────────────────────────────────┘
                             │ HTTP (localhost:5003)
                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        Flask Application                             │
│  ┌────────────────────────────────────────────────────────────────┐ │
│  │                         app.py                                  │ │
│  │   Routes: /, /setup, /fit-impact, /speed, /transition, /govern │ │
│  │   Filters: segment, category, region, horizon                   │ │
│  │   Exports: CSV, JSON                                            │ │
│  └────────────────────────────────────────────────────────────────┘ │
│                              │                                       │
│         ┌────────────────────┴────────────────────┐                 │
│         ▼                                          ▼                 │
│  ┌──────────────────┐                    ┌──────────────────┐       │
│  │    Analytics     │                    │     Utilities    │       │
│  │   fit_metrics    │                    │   data_loader    │       │
│  │ impact_calculator│                    │  data_validator  │       │
│  │  speed_metrics   │                    │     helpers      │       │
│  │transition_metrics│                    │     config       │       │
│  │  segmentation    │                    │                  │       │
│  └────────┬─────────┘                    └────────┬─────────┘       │
│           │                                       │                  │
│           └───────────────────┬───────────────────┘                  │
│                               ▼                                      │
│                    ┌──────────────────┐                              │
│                    │   Polars DataFrames                             │
│                    │   (In-Memory Data Store)                        │
│                    └─────────┬────────┘                              │
└──────────────────────────────┼──────────────────────────────────────┘
                               │
              ┌────────────────┴────────────────┐
              ▼                                  ▼
    ┌──────────────────┐              ┌──────────────────┐
    │  data/synth/     │              │  User Uploads    │
    │  (Synthetic CSV) │              │  (CSV/Excel)     │
    └──────────────────┘              └──────────────────┘
```

---

## Component Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                           PRESENTATION LAYER                         │
├─────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │                        templates/                                │ │
│  │  ┌─────────┐ ┌───────────────┐ ┌─────────┐ ┌────────────────┐   │ │
│  │  │base.html│ │fit_impact.html│ │speed.html│ │transition.html│   │ │
│  │  └─────────┘ └───────────────┘ └─────────┘ └────────────────┘   │ │
│  │  ┌──────────┐ ┌───────────┐ ┌─────────┐                         │ │
│  │  │setup.html│ │govern.html│ │about.html│                        │ │
│  │  └──────────┘ └───────────┘ └─────────┘                         │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │                         static/                                  │ │
│  │  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐     │ │
│  │  │ css/custom.css │  │js/chart-config │  │ js/tooltips.js │     │ │
│  │  └────────────────┘  └────────────────┘  └────────────────┘     │ │
│  └─────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                           BUSINESS LAYER                             │
├─────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                    src/analytics/                             │   │
│  │  ┌───────────────┐  ┌───────────────────┐  ┌──────────────┐  │   │
│  │  │ fit_metrics.py│  │impact_calculator.py│  │speed_metrics │  │   │
│  │  │  - calc_wape  │  │  - over_fcst_cost  │  │ - sig_latency│  │   │
│  │  │  - calc_mape  │  │  - under_fcst_cost │  │ - dec_latency│  │   │
│  │  │  - calc_bias  │  │  - value_potential │  │ - sla_comply │  │   │
│  │  └───────────────┘  └───────────────────┘  └──────────────┘  │   │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────┐  │   │
│  │  │transition_metric│  │ fva_analyzer.py │  │segmentation  │  │   │
│  │  │ - dependence %  │  │  - fva_contrib  │  │ - abc_xyz    │  │   │
│  │  │ - lt_reduction  │  │  - override_perf│  │ - lifecycle  │  │   │
│  │  └─────────────────┘  └─────────────────┘  └──────────────┘  │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                           DATA LAYER                                 │
├─────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                      src/utils/                               │   │
│  │  ┌────────────────┐  ┌─────────────────┐  ┌──────────────┐   │   │
│  │  │ data_loader.py │  │data_validator.py│  │  config.py   │   │   │
│  │  │  - load_csv    │  │ - check_schema  │  │ - SCHEMAS    │   │   │
│  │  │  - load_excel  │  │ - validate_refs │  │ - PATHS      │   │   │
│  │  │  - get_table   │  │ - get_report    │  │ - THRESHOLDS │   │   │
│  │  └────────────────┘  └─────────────────┘  └──────────────┘   │   │
│  └──────────────────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │                         data/                                 │   │
│  │  ┌────────────────────────┐  ┌────────────────────────────┐  │   │
│  │  │        synth/          │  │        uploads/            │  │   │
│  │  │  FACT_ACTUALS.csv      │  │  (user-uploaded files)     │  │   │
│  │  │  FACT_FORECASTS.csv    │  │                            │  │   │
│  │  │  FACT_INVENTORY.csv    │  │                            │  │   │
│  │  │  FACT_EXCEPTIONS.csv   │  │                            │  │   │
│  │  │  DIM_PRODUCT.csv       │  │                            │  │   │
│  │  │  DIM_LOCATION.csv      │  │                            │  │   │
│  │  └────────────────────────┘  └────────────────────────────┘  │   │
│  └──────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow

### 1. Data Ingestion Flow

```
User uploads CSV/Excel
        │
        ▼
┌───────────────────┐
│   data_loader.py  │──▶ Parse files into Polars DataFrames
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│ data_validator.py │──▶ Validate schemas, types, refs
└─────────┬─────────┘
          │
          ├──[Pass]──▶ Store in AppState (in-memory)
          │
          └──[Fail]──▶ Return validation errors to UI
```

### 2. Analytics Calculation Flow

```
User selects filters (segment, category, region, horizon)
        │
        ▼
┌───────────────────┐
│     app.py        │──▶ Parse filter params from request
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│  Analytics Module │──▶ Filter DataFrames, compute metrics
│  (fit_metrics)    │
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│  Jinja Template   │──▶ Render KPI cards, charts, tables
└─────────┬─────────┘
          │
          ▼
      HTML Response
```

### 3. Chart Rendering Flow

```
Backend computes aggregations
        │
        ▼
┌───────────────────┐
│  app.py route     │──▶ Prepare chart_data dict
└─────────┬─────────┘
          │
          ▼
┌───────────────────┐
│  Template <script>│──▶ Initialize Chart.js with data
└─────────┬─────────┘
          │
          ▼
Chart.js renders on canvas
```

---

## Key Design Decisions

### 1. **Local-First Architecture**
- All data stored in-memory using Polars DataFrames
- No database required (simplifies deployment)
- Fast filtering and aggregation

### 2. **MECE Page Structure**
| Priority | Pages | Purpose |
|----------|-------|---------|
| P1 | Setup, Fit/Impact, Speed, Transition | Core dashboards |
| P2 | Governance, Scenarios | Process & governance |
| PX | About, Help | Reference |

### 3. **Modular Analytics**
- Each dashboard has dedicated analytics module
- Reusable calculation functions
- Clear separation of concerns

### 4. **Progressive Enhancement**
- App works with minimal tables (FACT_ACTUALS, FACT_FORECASTS, DIM_PRODUCT)
- Additional features unlock with optional tables
- Graceful degradation when data missing

---

## Technology Choices

| Component | Choice | Rationale |
|-----------|--------|-----------|
| **Web Framework** | Flask | Lightweight, Jinja2 templating, easy to deploy |
| **Data Processing** | Polars | Fast, memory-efficient, modern API |
| **Charts** | Chart.js | CDN-based, mobile-friendly, good defaults |
| **Icons** | Font Awesome | Comprehensive, CDN-based |
| **Styling** | CSS Variables | Consistent with app3, easy theming |

---

## Security Considerations

| Risk | Mitigation |
|------|------------|
| File upload attacks | Validate file extensions, size limits |
| Path traversal | Use safe path handling, no user paths |
| XSS | Jinja2 auto-escaping enabled |
| CSRF | Flask secret key, form validation |

---

## Performance Targets

| Metric | Target |
|--------|--------|
| Page load | < 2 seconds |
| Filter update | < 500ms |
| Chart render | < 300ms |
| CSV export | < 1 second for 10K rows |
