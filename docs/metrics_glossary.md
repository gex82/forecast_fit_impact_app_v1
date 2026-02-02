# Forecast Dashboard - Metrics & Glossary

## Forecast Fit Metrics

| Metric | Formula | Description | Good Value |
|--------|---------|-------------|------------|
| **WAPE** | Σ\|Actual - Forecast\| / Σ Actual | Weighted Absolute Percentage Error. Industry-standard for forecast accuracy. Weights by volume. | < 15% |
| **MAPE** | (1/n) × Σ(\|Actual - Forecast\| / Actual) | Mean Absolute Percentage Error. Simple average, treats all items equally. | < 20% |
| **Bias** | Σ(Forecast - Actual) / Σ Actual | Measures systematic over/under forecasting. Positive = over-forecast. | ±5% |
| **RMSE** | √(Σ(Actual - Forecast)² / n) | Root Mean Square Error. Penalizes large errors more heavily. | Context-dependent |

---

## Impact Metrics

| Metric | Formula | Description |
|--------|---------|-------------|
| **Over-Forecast Cost** | Σ(Forecast - Actual when positive) × unit_cost × carry_rate | Cost of carrying excess inventory due to over-forecasting |
| **Under-Forecast Cost** | Σ(Actual - Forecast when positive) × margin | Lost margin from stockouts due to under-forecasting |
| **Total Forecast Error Cost** | Over-Forecast Cost + Under-Forecast Cost | Total financial impact of forecast errors |
| **Value Potential** | Target Error Cost - Current Error Cost | $ opportunity if target accuracy achieved |

---

## Speed & S&OE Metrics

| Metric | Formula | Description | Good Value |
|--------|---------|-------------|------------|
| **Signal Latency** | Avg(exception_created - signal_detected) | Time from demand signal to exception creation | < 1 day |
| **Decision Latency** | Avg(decision_made - exception_created) | Time from exception to decision | < 2 days |
| **Execution Latency** | Avg(resolution - decision_made) | Time from decision to resolution | < 5 days |
| **Total Latency** | Signal + Decision + Execution | End-to-end exception handling time | < 7 days |
| **SLA Compliance** | (Exceptions resolved within SLA) / (Total exceptions) | % meeting service level agreement | > 85% |

---

## Segmentation

### ABC Classification (Value-based)
| Class | Volume % | Revenue % | Description |
|-------|----------|-----------|-------------|
| **A** | ~20% | ~80% | High-value items, tight control |
| **B** | ~30% | ~15% | Medium-value, moderate control |
| **C** | ~50% | ~5% | Low-value, minimal control |

### XYZ Classification (Variability-based)
| Class | CoV Range | Description |
|-------|-----------|-------------|
| **X** | < 0.5 | Low variability, highly predictable |
| **Y** | 0.5 - 1.0 | Medium variability, moderately predictable |
| **Z** | > 1.0 | High variability, difficult to predict |

### Combined Segmentation Matrix
```
         Value
         High (A)    Med (B)     Low (C)
    X    AX: Core    BX: Stable  CX: Tail
Var Y    AY: Focus   BY: Manage  CY: Review
    Z    AZ: Alert   BZ: Buffer  CZ: Phase Out
```

---

## Transition Metrics

| Metric | Formula | Description |
|--------|---------|-------------|
| **China Dependence %** | SKUs sourced from CN / Total SKUs | Pre-transition exposure |
| **Lead Time Reduction** | Avg(pre_lead_time - post_lead_time) | Days saved per order |
| **Transition Cost** | One-time costs for qualification, tooling, etc. | Investment required |
| **Service Improvement** | (Post SL% - Pre SL%) | Expected service level uplift |
| **Inventory Reduction** | (Pre Inv Days - Post Inv Days) × daily_usage × cost | Working capital release |

---

## FVA (Forecast Value Add) Metrics

| Metric | Formula | Description |
|--------|---------|-------------|
| **Naïve Accuracy** | WAPE of simple forecast (e.g., last period) | Baseline for comparison |
| **Statistical Accuracy** | WAPE of statistical model | Algorithm contribution |
| **Consensus Accuracy** | WAPE after planner adjustments | Human judgment value |
| **FVA** | Prior stage WAPE - Current stage WAPE | Value added by each stage |

---

## Dashboard Priority Mapping

### P1 Dashboards (Core)
| Tab | Primary Metrics | Secondary Metrics |
|-----|-----------------|-------------------|
| **Fit & Impact** | WAPE, Bias, Impact $ | MAPE, Value Potential, FVA |
| **Speed & S&OE** | Signal/Decision Latency, SLA % | Exception Volume, Action ROI |
| **Transition** | Dependence %, Lead Time Reduction | Transition Cost, Service Improvement |

### P2 Pages (Governance)
| Tab | Contents |
|-----|----------|
| **Governance** | RACI, Cadence, Data Tracker, Assumption Log |
| **Scenarios** | Saved assumption sets, shock simulations |

---

## Thresholds & Targets

### Forecast Accuracy Targets
| Horizon | Target WAPE | Alert Threshold |
|---------|-------------|-----------------|
| 1-4 weeks | < 12% | > 18% |
| 5-12 weeks | < 18% | > 25% |
| 13-26 weeks | < 25% | > 35% |

### Speed SLA Targets
| Exception Type | SLA Days | Priority |
|----------------|----------|----------|
| Stockout Risk | 2 | Critical |
| Demand Spike | 3 | High |
| Inbound Delay | 5 | Medium |
| Excess Alert | 7 | Low |

### Bias Thresholds
| Range | Status | Action |
|-------|--------|--------|
| ±3% | 🟢 Green | Monitor |
| ±3-8% | 🟡 Yellow | Investigate |
| > ±8% | 🔴 Red | Immediate correction |
