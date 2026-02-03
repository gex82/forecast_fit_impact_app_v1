# Forecast Dashboard - App Improvements Plan

## Summary

This document outlines issues identified during app review and the improvements needed to make the application production-ready and user-friendly.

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

### Phase 1: Critical Fixes (Day 1)
- [ ] Fix dropdown CSS styling
- [ ] Add currency symbols to Impact Cost, Value Potential
- [ ] Add percent symbols to WAPE, Bias, SLA
- [ ] Add "days" suffix to latency metrics

### Phase 2: Governance Functionality (Days 2-3)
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
