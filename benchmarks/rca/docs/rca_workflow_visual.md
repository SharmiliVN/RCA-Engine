# RCA Workflow Visual - Internal (Comparison-Only Model)

## 1) End-to-End Flow

```
START
  │
  ├─────────────────────────────────────────────────────┐
  │ PHASE 1: PREFLIGHT                                  │
  │ - file_check, db_check, recon_check                 │
  │ - Critical failure? => ABORT                        │
  └──────────────────────────────┬──────────────────────┘
                                 │
                                 ▼
  ┌─────────────────────────────────────────────────────┐
  │ PHASE 2: RECON GATE                                 │
  │ - Inspect recon diffs                               │
  │ - all diff == 0 => ALL_OK short-circuit            │
  │ - any diff != 0 => deep stage comparison           │
  └──────────────────────────────┬──────────────────────┘
                                 │
                      ┌──────────┴──────────┐
                      │                     │
                      ▼                     ▼
               ALL_OK PATH            DEEP ANALYSIS PATH
                      │                     │
                      │          ┌──────────────────────────────────┐
                      │          │ PHASE 3: STAGE COMPARISONS       │
                      │          │ - Load Excel datasets             │
                      │          │ - Load DB datasets                │
                      │          │ - Iterate pipeline.stages         │
                      │          │ - Apply mapping + validations     │
                      │          └──────────────────┬───────────────┘
                      │                             │
                      └──────────────┬──────────────┘
                                     │
                                     ▼
                      ┌──────────────────────────────────┐
                      │ PHASE 4: LLM DIAGNOSIS           │
                      │ - Consume stage mismatch evidence│
                      │ - Explain root cause hypothesis  │
                      │ - Suggest actions               │
                      └──────────────────┬───────────────┘
                                         │
                                         ▼
                      ┌──────────────────────────────────┐
                      │ PHASE 5: REPORT                  │
                      │ - structured summary + details   │
                      │ - send email output              │
                      └──────────────────────────────────┘
```

---

## 2) Stage Engine (Config Driven)

Each stage is executed from YAML:

```
for stage in rca.pipeline.stages:
    excel_rows = excel_data[stage.excel_source]
    db_rows    = db_data[stage.db_source]
    mapped_excel_rows = apply(column_mapping)
    run(validations)
```

### Standard Stage Pattern (Most Benchmarks)
- `raw_data`
- `outliers`
- `retained_data`
- `final_output`

---

## 3) Dataset Linkage Model

```
Excel extraction table_name  --->  stage.excel_source
DB query key                 --->  stage.db_source
stage.column_mapping         --->  field normalization
stage.validations            --->  comparison checks
```

### DB key normalization
If query key is `raw_data_query`, runtime dataset key becomes `raw_data`.

---

## 4) Validation Model (Current)

### count_match
- compares row counts between Excel and DB stage datasets

### value_match
- compares value fields using key fields
- supports tolerance and precision controls

No benchmark recomputation is required by default.

---

## 5) Header Mismatch Handling

### Different Header Names
Use `column_mapping`:

```
"TENOR" -> "tenor_name"
"BANK"  -> "contributor"
"VAL"   -> "rate"
```

### No Header Sheets
If `has_header: false`, parser generates `col_0`, `col_1`, ...
Map positional columns in `column_mapping`.

---

## 6) Decision View

```
recon diff all zero?
  ├─ yes -> ALL_OK -> concise RCA report
  └─ no  -> stage-by-stage comparison -> LLM diagnosis report
```

---

## 7) Output Interpretation

### Stage PASS
Excel and DB aligned for configured checks.

### Stage FAIL
Mismatch found in counts or values; stage likely mismatch origin.

### Stage WARNING
Partial comparison or unknown validation type; review stage config.

---

## 8) Internal Checklist Before Enabling New Benchmark

1. `db_queries` return expected columns
2. `table_name` in Excel extraction is stable and referenced by stage
3. `column_mapping` covers key/value fields used by validations
4. `key_columns` uniquely identify records for `value_match`
5. `rate_decimal_precision` and `default_tolerance` are set appropriately
6. benchmark knowledge doc exists for richer LLM diagnosis

---

## 9) Practical Example (Abstract)

```
Stage: raw_data
  excel_source: poll_data_submissions
  db_source: raw_data
  validations: count_match + value_match(rate by tenor+contributor)

Result:
  count_match: FAIL (Excel 36 vs DB 35)
  value_match: PASS for available rows

Interpretation:
  likely missing DB row in raw ingestion path
```

---

## 10) Operational Principle

**RCA should localize mismatch stage and explain likely operational cause.**

It should not replicate benchmark computation logic unless a benchmark explicitly requires custom stage validation.
