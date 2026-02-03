# Forecast Dashboard - App Improvements Plan

## Summary

This document outlines issues identified during app review and the improvements needed to make the application production-ready and user-friendly.

---

## 🔴🔴 CRITICAL MISSING: Core Setup Configuration Panel

### Discovery from Excel Workbook

The `P1_CORE_SETUP` sheet in the master Excel workbook contains **critical configuration parameters** that drive ALL calculations across all dashboards. **This is currently NOT implemented in the app.**

Without this, the app uses hardcoded defaults that users cannot modify, making scenario analysis and what-if modeling impossible.

### Parameters Found in P1_CORE_SETUP

#### 1. Evaluation Controls
| Parameter | Example Value | Purpose |
|-----------|---------------|---------|
| Eval Start Week | 2025-07-07 | Start of analysis window |
| Eval End Week | 2025-09-22 | End of analysis window |
| Selected Horizon (wks) | 2 | Forecast horizon for calculations |
| Include Channels | ALL | Channel filter |
| Include Markets | ALL | Market filter |
| Currency | USD | Display currency |

#### 2. Performance Targets
| Parameter | Example Value | Purpose |
|-----------|---------------|---------|
| Target WAPE (Units) | 22% | Accuracy target |
| Target Bias Abs | 8% | Bias threshold |
| Target Volatility CoV | 0.55 | Demand variability target |
| Target Signal Latency (hrs) | 24 | Speed target |
| Target Decision Latency (hrs) | 24 | Speed target |
| Target Execution Latency (hrs) | 72 | Speed target |
| Target SLA Met % | 85% | Compliance target |
| Target LeadTime Fit % | 80% | Transition target |

#### 3. Impact Model Assumptions
| Parameter | Example Value | Purpose |
|-----------|---------------|---------|
| Carrying Cost / week (% of unit cost) | 0.6% | Inventory holding cost |
| Markdown Cost (% of price for excess) | 20% | Excess inventory cost |
| Lost Margin Multiplier (stockout) | 1.0 | Stockout penalty |
| Expedite Premium (% of unit cost) | 35% | Expedite cost |
| Service Lost-Sales Factor | 60% | Lost sales due to stockout |
| Impact Threshold (% of revenue) | 3% | Alert threshold |

#### 4. Segmentation Thresholds (ABC/XYZ)
| Parameter | Example Value | Purpose |
|-----------|---------------|---------|
| A Rank Max (top N SKUs) | 3 | Top tier count |
| B Rank Max (next N SKUs) | 6 | Middle tier count |
| X CoV Max | 0.3 | Low variability threshold |
| Y CoV Max | 0.7 | Medium variability threshold |

#### 5. Score Weights (for Scorecard)
| Parameter | Example Value | Purpose |
|-----------|---------------|---------|
| Weight: Performance | 40% | Accuracy contribution |
| Weight: Financial Impact | 30% | Impact contribution |
| Weight: Speed (S&OE) | 20% | Speed contribution |
| Weight: Capability / Fit | 10% | Checklist contribution |

### Required Implementation

#### Option A: Core Setup Page (Recommended)
Create a dedicated **Setup > Configuration** tab with:

1. **Parameter Groups** - Collapsible sections for each category
2. **Editable Fields** - Input controls for each parameter
3. **Validation** - Ensure weights sum to 100%, dates are valid, etc.
4. **Save as Scenario** - Save current config as a named scenario
5. **Load Defaults** - Reset to baseline values
6. **Upload Config** - Import from CSV/JSON matching Excel format

**UI Mockup**:
```
┌─────────────────────────────────────────────────────────────┐
│ Setup > Configuration                        [Save] [Reset] │
├─────────────────────────────────────────────────────────────┤
│ ▼ Evaluation Controls                                        │
│   Eval Start Week: [2025-07-07] Eval End Week: [2025-09-22] │
│   Horizon: [2 weeks ▼]  Currency: [USD ▼]                   │
│   Channels: [ALL ▼]     Markets: [ALL ▼]                    │
├─────────────────────────────────────────────────────────────┤
│ ▼ Performance Targets                                        │
│   Target WAPE: [22]%    Target Bias: [8]%                   │
│   Target CoV: [0.55]    Target SLA: [85]%                   │
├─────────────────────────────────────────────────────────────┤
│ ▼ Impact Model Assumptions                                   │
│   Carrying Cost/wk: [0.6]%  Markdown: [20]%                 │
│   Lost Margin Mult: [1.0]   Expedite Premium: [35]%         │
│   Lost-Sales Factor: [60]%  Impact Threshold: [3]%          │
├─────────────────────────────────────────────────────────────┤
│ ▼ Segmentation Thresholds                                    │
│   A Rank Max: [3]  B Rank Max: [6]                          │
│   X CoV Max: [0.3]  Y CoV Max: [0.7]                        │
├─────────────────────────────────────────────────────────────┤
│ ▼ Score Weights (must sum to 100%)                          │
│   Performance: [40]%  Impact: [30]%                         │
│   Speed: [20]%        Fit: [10]%     Total: 100% ✓          │
└─────────────────────────────────────────────────────────────┘
```

#### Option B: Upload Core Setup Table
Allow users to upload `CORE_SETUP.csv` matching the Excel format:
```csv
Parameter,Value
eval_start_week,2025-07-07
eval_end_week,2025-09-22
target_wape,0.22
carrying_cost_pct,0.006
...
```

### Integration with Scenario Library

When user saves configuration:
1. **Create New Scenario** - Prompt for name and description
2. **Store Parameters** - Save to `data/scenarios/{scenario_id}.json`
3. **Link to Dashboards** - All analytics modules read active scenario config
4. **Compare Scenarios** - Show side-by-side metrics with different configs

### New Files Required

| File | Purpose |
|------|---------|
| `src/utils/config_manager.py` | Load/save configuration parameters |
| `templates/config.html` | Configuration UI page |
| `data/config/default.json` | Default parameter values |
| `data/config/schema.json` | Validation schema |

### Impact on Existing Analytics

All analytics modules must be updated to accept config parameters:

```python
# Before (hardcoded)
def calculate_wape(actuals, forecasts):
    return abs_error / actual_total

# After (configurable)
def calculate_wape(actuals, forecasts, config: dict):
    target = config.get('target_wape', 0.22)
    wape = abs_error / actual_total
    status = 'good' if wape <= target else 'alert'
    return {'wape': wape, 'target': target, 'status': status}
```

---

## 🔴 Critical Issues

### 1. Dropdown Menus: White-on-White Text
**Problem**: Select dropdowns use transparent background with white text. When the browser renders the native dropdown options, they appear as white text on a white/light background—unreadable.

**Location**: `static/css/custom.css` lines 168-175

**Fix**:
```css
.filter select,
.filter input {
  background: var(--bg-tertiary);  /* Changed from transparent */
  border: 1px solid rgba(255,255,255,0.15);
  color: var(--text-primary);
  font-size: 13px;
  outline: none;
  padding: 6px 10px;
  border-radius: 6px;
  cursor: pointer;
}

.filter select option {
  background: var(--bg-secondary);
  color: var(--text-primary);
}
```

---

### 2. Missing Currency/Unit Symbols on KPI Cards
**Problem**: KPI values like "Impact Cost", "Value Potential", "Transition Cost" display raw numbers without `$` or `%` symbols.

**Locations**:
- `templates/fit_impact.html` - Impact Cost, Value Potential
- `templates/transition.html` - Transition Cost, Service Improvement
- `templates/speed.html` - Latency values missing "days" suffix

**Fix** (in `app.py` or template):
```python
# Backend formatting
def format_currency(value):
    return f"${value:,.0f}" if value >= 0 else f"-${abs(value):,.0f}"

def format_percent(value):
    return f"{value:.1f}%"

def format_days(value):
    return f"{value:.1f} days"
```

Or update templates:
```html
<!-- Impact Cost -->
<div class="kpi">${{ metrics.impact_cost | default(0) | round(0) | int | format_number }}</div>
```

---

## 🟡 Functional Issues

### 3. Data Request Tracker Does Nothing
**Problem**: The "Add Request" button has no action. Form submits nowhere.

**Current State**: `govern.html` line 46 - button with no handler

**Improvement**:
1. Store requests in a session/JSON file
2. Display existing requests in a table below the form
3. Add status tracking (Open, In Progress, Closed)
4. Export capability

**New Features**:
- `/api/data-requests` POST endpoint
- Request list table with status badges
- Edit/delete buttons per row
- Export to CSV

---

### 4. Assumption Log Has No Effect
**Problem**: "Save Assumption" button does nothing. Users can't see saved assumptions or apply them.

**Current State**: `govern.html` line 55 - button with no handler

**Improvement - Make Assumptions Affect Scenarios**:

1. **Parameter Types** - Add structured assumption inputs:
   - Demand Adjustment (%, +/-)
   - Cost Adjustment (%, +/-)
   - Lead Time Override (days)
   - Service Level Target (%)

2. **Save to Scenario** - Link assumptions to scenario library:
   - When saving, create/update a scenario
   - Store parameters in `data/scenarios/` as JSON

3. **Apply to Dashboards** - Recalculate metrics with modified parameters:
   - Show "What-if" comparison vs baseline
   - Highlight differences in charts

**New UI Elements**:
- Dropdown: Link to existing scenario or create new
- Slider/input for each parameter type
- Preview of impact before saving
- Table showing all saved assumptions with delete option

---

### 5. Scenario Library Non-Functional
**Problem**: "Load" button on scenarios does nothing. No way to create, edit, or delete scenarios.

**Current State**: `govern.html` lines 60-70 - static table

**Improvement**:
1. Backend scenario storage (`data/scenarios/*.json`)
2. Load scenario → applies parameters → recalculates all dashboards
3. Create scenario form with parameter inputs
4. Delete/duplicate options
5. Compare two scenarios side-by-side

---

## 🟢 UX Improvements

### 6. Add Tooltips Everywhere
**Problem**: No help text for filters, KPIs, or chart titles.

**Fix**: Add `data-tooltip` attributes and CSS:
```html
<h3>WAPE <span class="tooltip-icon" data-tooltip="Weighted Absolute Percentage Error - industry standard forecast accuracy metric">ⓘ</span></h3>
```

**Key Tooltips Needed**:
| Element | Tooltip Text |
|---------|--------------|
| WAPE | Weighted Absolute Percentage Error. Lower is better. Target: <15% |
| Bias | Positive = over-forecast, Negative = under-forecast. Target: ±5% |
| Impact Cost | Financial exposure from forecast errors (over + under) |
| Signal Latency | Days from demand signal detection to exception creation |
| SLA Compliance | % of exceptions resolved within target time |

---

### 7. Add Table Sorting
**Problem**: Tables cannot be sorted by column. Users can't find top errors easily.

**Fix**: Add sortable headers with JS:
```javascript
function sortTable(tableId, columnIndex) {
  // Toggle sort direction
  // Re-render rows
}
```

Add sort indicators (▲/▼) to headers.

---

### 8. Empty States
**Problem**: When no data is loaded, pages show broken/empty charts.

**Fix**: Add conditional messaging:
```html
{% if not metrics %}
<div class="empty-state">
  <i class="fa fa-database"></i>
  <p>No data loaded. <a href="{{ url_for('setup') }}">Upload data</a> to get started.</p>
</div>
{% endif %}
```

---

### 9. Loading States
**Problem**: No feedback during filter changes or data loads.

**Fix**: Add spinner overlay:
```html
<div id="loading-overlay" class="hidden">
  <div class="spinner"></div>
</div>
```

---

### 10. Chart Axis Labels & Legends
**Problem**: Charts lack clear axis labels and units.

**Fix**: Update Chart.js options:
```javascript
options: {
  scales: {
    y: { 
      title: { display: true, text: 'Error (%)' },
      ticks: { callback: function(value) { return value + '%'; } }
    }
  },
  plugins: {
    legend: { position: 'top' },
    tooltip: { callbacks: { label: function(ctx) { return '$' + ctx.raw.toLocaleString(); } } }
  }
}
```

---

## 📋 Implementation Tasks

### Phase 0: Core Setup Configuration (Days 1-2) ⭐ NEW
- [ ] Create `src/utils/config_manager.py` with parameter schema
- [ ] Create `data/config/default.json` with baseline values from Excel
- [ ] Create `templates/config.html` configuration UI page
- [ ] Add configuration route in `app.py`
- [ ] Add collapsible sections for each parameter group
- [ ] Implement validation (weights sum to 100%, valid dates, etc.)
- [ ] Add "Save as Scenario" functionality
- [ ] Add "Load Defaults" reset button
- [ ] Add "Upload Config" CSV/JSON import
- [ ] Update all analytics modules to accept config dict
- [ ] Add active config indicator in navbar

### Phase 1: Critical UI Fixes (Day 3)
- [ ] Fix dropdown CSS styling (white-on-white issue)
- [ ] Add currency symbols to Impact Cost, Value Potential
- [ ] Add percent symbols to WAPE, Bias, SLA
- [ ] Add "days" suffix to latency metrics

### Phase 2: Governance Functionality (Days 4-5)
- [ ] Create `/api/data-requests` endpoint
- [ ] Create `DataRequestTracker` class with persistence
- [ ] Add request list table to govern.html
- [ ] Create `/api/assumptions` endpoint
- [ ] Create `AssumptionLog` class with scenario linking
- [ ] Add assumption list table to govern.html

### Phase 3: Scenario Engine (Days 4-5)
- [ ] Create `ScenarioManager` class
- [ ] Implement scenario parameter schema
- [ ] Create scenario CRUD endpoints
- [ ] Update all analytics to accept scenario overrides
- [ ] Add "Active Scenario" indicator in navbar
- [ ] Add scenario comparison view

### Phase 4: UX Polish (Day 6)
- [ ] Add tooltips to all KPI cards
- [ ] Add tooltips to all filter labels
- [ ] Implement table sorting
- [ ] Add empty state messaging
- [ ] Add loading spinner
- [ ] Improve chart formatting (legends, axis labels)

### Phase 5: Testing (Day 7)
- [ ] Manual test all forms
- [ ] Verify scenario load/save cycle
- [ ] Test data export functions
- [ ] Cross-browser testing (Chrome, Firefox, Edge)

---

## New Files to Create

| File | Purpose |
|------|---------|
| `src/utils/data_request_tracker.py` | Request storage and management |
| `src/utils/assumption_manager.py` | Assumption storage with scenario linkage |
| `src/utils/scenario_manager.py` | Scenario CRUD and parameter application |
| `data/requests.json` | Persisted data requests |
| `data/assumptions.json` | Persisted assumptions |
| `data/scenarios/` | Scenario parameter files |
| `static/js/tables.js` | Table sorting functionality |
| `static/js/forms.js` | Governance form handlers |

---

## Backend API Additions

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/data-requests` | GET, POST | List and create data requests |
| `/api/data-requests/<id>` | PUT, DELETE | Update/delete request |
| `/api/assumptions` | GET, POST | List and create assumptions |
| `/api/assumptions/<id>/apply` | POST | Apply assumption to scenario |
| `/api/scenarios` | GET, POST | List and create scenarios |
| `/api/scenarios/<id>/load` | POST | Set active scenario |
| `/api/scenarios/<id>` | PUT, DELETE | Update/delete scenario |

---

## Scenario Parameter Schema

```json
{
  "id": "scenario_001",
  "name": "Demand Spike Q4",
  "created_at": "2026-02-03T09:00:00",
  "parameters": {
    "demand_adjustment_pct": 15,
    "cost_adjustment_pct": 0,
    "lead_time_override_days": null,
    "service_level_target_pct": 95,
    "horizon_weeks": "1-4"
  },
  "assumptions": [
    { "text": "Q4 seasonal uplift", "owner": "Demand Planning", "review_date": "2026-02-15" }
  ],
  "status": "draft"
}
```
