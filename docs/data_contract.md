# Forecast Dashboard - Data Contract

## Overview

This document defines the expected data schema for all tables required by the Forecast Dashboard application. Data can be uploaded as individual CSV files or as an Excel workbook with named sheets.

---

## Fact Tables

### FACT_ACTUALS
Historical demand/sales actuals for forecast accuracy measurement.

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `date` | DATE | ✓ | Period date (weekly/daily) |
| `sku_id` | STRING | ✓ | Product SKU identifier |
| `location_id` | STRING | ✓ | Location/market identifier |
| `channel` | STRING | | Sales channel (DTC, Wholesale, Marketplace) |
| `quantity` | FLOAT | ✓ | Actual units sold/demanded |
| `revenue` | FLOAT | | Revenue in local currency |

---

### FACT_FORECASTS
Forecast values at various horizons for comparison against actuals.

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `date` | DATE | ✓ | Forecast date (when forecasted) |
| `target_date` | DATE | ✓ | Target period being forecasted |
| `sku_id` | STRING | ✓ | Product SKU identifier |
| `location_id` | STRING | ✓ | Location/market identifier |
| `horizon_weeks` | INT | ✓ | Forecast horizon (1, 4, 8, 12, etc.) |
| `forecast_qty` | FLOAT | ✓ | Forecasted units |
| `forecast_source` | STRING | | Source (Statistical, Consensus, Final) |
| `override_flag` | BOOL | | Was this value overridden? |
| `confidence_level` | FLOAT | | Confidence interval (0-1) |

---

### FACT_INVENTORY
Inventory positions for impact cost calculations.

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `date` | DATE | ✓ | Snapshot date |
| `sku_id` | STRING | ✓ | Product SKU identifier |
| `location_id` | STRING | ✓ | Location/DC/plant identifier |
| `on_hand_qty` | FLOAT | ✓ | On-hand inventory units |
| `in_transit_qty` | FLOAT | | In-transit inventory |
| `safety_stock` | FLOAT | | Safety stock target |
| `reorder_point` | FLOAT | | Reorder point |
| `days_of_supply` | FLOAT | | Calculated DOS |
| `unit_cost` | FLOAT | | Unit cost for impact calcs |

---

### FACT_EXCEPTIONS
Exception queue for S&OE speed analysis.

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `exception_id` | STRING | ✓ | Unique exception ID |
| `created_date` | DATE | ✓ | When exception was created |
| `signal_date` | DATE | | When demand signal was detected |
| `decision_date` | DATE | | When decision was made |
| `resolution_date` | DATE | | When exception was resolved |
| `sku_id` | STRING | ✓ | Related product SKU |
| `location_id` | STRING | | Related location |
| `exception_type` | STRING | ✓ | Type (stockout_risk, spike, inbound_delay, excess) |
| `severity` | STRING | | Severity level (high, medium, low) |
| `recommended_action` | STRING | | System recommendation |
| `actual_action` | STRING | | Action taken |
| `owner` | STRING | | Assigned owner |
| `status` | STRING | ✓ | Status (open, in_progress, resolved, expired) |
| `impact_value` | FLOAT | | Estimated $ impact |
| `sla_target_days` | INT | | SLA target in days |

---

## Dimension Tables

### DIM_PRODUCT
Product/SKU master data.

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `sku_id` | STRING | ✓ | Unique SKU identifier |
| `sku_name` | STRING | ✓ | Product name |
| `category` | STRING | ✓ | Category (Drinkware, Coolers, Equipment) |
| `subcategory` | STRING | | Subcategory |
| `lifecycle_stage` | STRING | | Stage (new, growth, mature, decline) |
| `abc_class` | STRING | | ABC classification (A, B, C) |
| `xyz_class` | STRING | | XYZ classification (X, Y, Z) |
| `unit_cost` | FLOAT | | Standard unit cost |
| `unit_price` | FLOAT | | Standard selling price |
| `margin_pct` | FLOAT | | Gross margin % |
| `source_country` | STRING | | Primary sourcing country |
| `lead_time_days` | INT | | Standard lead time |

---

### DIM_LOCATION
Location/market master data.

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `location_id` | STRING | ✓ | Unique location identifier |
| `location_name` | STRING | ✓ | Location name |
| `location_type` | STRING | | Type (DC, Plant, Market) |
| `region` | STRING | ✓ | Region (US-East, US-West, CA, EMEA, APAC) |
| `country` | STRING | | Country code |
| `timezone` | STRING | | Timezone |
| `is_nearshore` | BOOL | | Nearshore facility flag |

---

### DIM_TIME
Calendar/fiscal period dimension.

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `date` | DATE | ✓ | Calendar date |
| `week_id` | STRING | | ISO week identifier |
| `month_id` | STRING | | Month identifier |
| `quarter` | STRING | | Quarter (Q1, Q2, Q3, Q4) |
| `fiscal_year` | INT | | Fiscal year |
| `is_peak_season` | BOOL | | Peak season flag |

---

### DIM_SEGMENT
Segmentation rules and thresholds.

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `segment_id` | STRING | ✓ | Segment identifier (e.g., "AX", "BY") |
| `abc_class` | STRING | ✓ | ABC component |
| `xyz_class` | STRING | ✓ | XYZ component |
| `description` | STRING | | Segment description |
| `forecast_method` | STRING | | Recommended forecast method |
| `safety_stock_method` | STRING | | Recommended SS method |
| `review_frequency` | STRING | | Review cadence |

---

## Transition Tables (Optional)

### FACT_TRANSITION
CN→MX sourcing transition tracking.

| Column | Type | Required | Description |
|--------|------|----------|-------------|
| `sku_id` | STRING | ✓ | Product SKU |
| `transition_status` | STRING | ✓ | Status (not_started, in_progress, completed) |
| `pre_source_country` | STRING | | Original source (CN) |
| `post_source_country` | STRING | | Target source (MX) |
| `pre_lead_time_days` | INT | | Original lead time |
| `post_lead_time_days` | INT | | New lead time |
| `transition_start_date` | DATE | | Transition start |
| `transition_end_date` | DATE | | Transition completion |
| `transition_cost` | FLOAT | | One-time transition cost |

---

## Validation Rules

### Required Tables
The following tables MUST be present for basic functionality:
- `FACT_ACTUALS`
- `FACT_FORECASTS`
- `DIM_PRODUCT`
- `DIM_LOCATION`

### Optional Tables
These enhance functionality but are not required:
- `FACT_INVENTORY` (for impact cost)
- `FACT_EXCEPTIONS` (for Speed dashboard)
- `FACT_TRANSITION` (for Transition dashboard)
- `DIM_TIME`
- `DIM_SEGMENT`

### Data Quality Checks
1. **Date ranges**: FACT tables should have overlapping date ranges
2. **Referential integrity**: All `sku_id` in FACT tables should exist in DIM_PRODUCT
3. **No nulls in required columns**: Validation fails if required columns have nulls
4. **Reasonable ranges**: Quantities > 0, dates within expected range

---

## Example Data Shapes

### Minimum Viable Dataset
```
FACT_ACTUALS: 5,000+ rows (100 SKUs × 50 weeks)
FACT_FORECASTS: 20,000+ rows (multiple horizons)
DIM_PRODUCT: 100+ rows
DIM_LOCATION: 5+ rows
```

### Full Demo Dataset
```
FACT_ACTUALS: 26,000 rows
FACT_FORECASTS: 104,000 rows
FACT_INVENTORY: 5,200 rows
FACT_EXCEPTIONS: 1,000 rows
FACT_TRANSITION: 100 rows
DIM_PRODUCT: 100 rows
DIM_LOCATION: 5 rows
DIM_TIME: 365 rows
DIM_SEGMENT: 9 rows
```
