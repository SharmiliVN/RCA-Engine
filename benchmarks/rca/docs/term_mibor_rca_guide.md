# Term MIBOR RCA - End User Configuration Guide

## 1) RCA Agent Goal

The RCA agent is a **comparison and diagnosis agent**.

It does **not** recompute benchmark methodology. Instead, it:
1. Collects status from PM checks (`file_check`, `db_check`, `recon_check`)
2. Extracts datasets from Excel working file and DB queries
3. Compares stage datasets based on YAML configuration
4. Flags where mismatch starts (stage-level detection)
5. Uses LLM to explain likely root cause using evidence + benchmark knowledge docs

---

## 2) Process Flow (What the Agent Does)

### Phase 1: Preflight
- Validate tool availability and benchmark status
- Abort only on critical failure (e.g., no scrutiny or no published data)

### Phase 2: Recon Gate
- Read recon output (`published_rate` vs `scrutiny_rate`)
- If all `diff == 0`: short-circuit and return `ALL_OK`
- If any `diff != 0`: run deep stage comparisons

### Phase 3: Stage Comparisons (Config-Driven)
- Execute stages from `rca.pipeline.stages` in YAML order
- For each stage:
  - Pull Excel dataset from `excel_source` (table_name)
  - Pull DB dataset from `db_source` (db_queries key)
  - Apply `column_mapping`
  - Run configured validations (`count_match`, `value_match`, etc.)

### Phase 4: LLM Diagnosis
- LLM receives stage outputs and mismatch evidence
- LLM explains likely failure origin and impact path
- LLM suggests review actions

---

## 3) Configuration Contract (Required for End Users)

The framework is fully controlled through benchmark YAML under `rca`.

### 3.1 `db_queries`
- Define one query per dataset you want to compare
- Query key is used as dataset name for `db_source`
- If key ends with `_query`, framework strips suffix automatically
  - `raw_data_query` becomes dataset key `raw_data`

### 3.2 `working_file.sheets[].tables[].table_name`
- Each extracted Excel table must have a `table_name`
- `table_name` is used by stage `excel_source`

### 3.3 `pipeline.stages`
Each stage must define:
- `stage_name`: logical name shown in RCA outputs
- `excel_source`: Excel dataset key (`table_name`)
- `db_source`: DB dataset key (`db_queries` key after optional `_query` strip)
- `column_mapping`: map Excel columns to canonical DB-like names
- `validations`: list of comparison checks

### 3.4 `validation_rules`
Keep only generic comparison controls:
- `rate_decimal_precision`
- `default_tolerance`

Do not add benchmark computation rules here (e.g., outlier formulas, minimum quotes) unless you explicitly need them for a custom stage.

---

## 4) Minimal Stage Pattern (Recommended for 80% Benchmarks)

Most benchmarks follow this stage sequence:
- `raw_data`
- `outliers`
- `retained_data`
- `final_output`

Use this stage structure and only change:
- DB table/query names
- Excel sheet/table extraction definitions
- Column mapping per benchmark

---

## 5) Example: Comparison-Only YAML Pattern

```yaml
rca:
  enabled: true

  db_queries:
    raw_data_query: |
      SELECT tenor_name, contributor, rate
      FROM tb_term_mibor_raw_data
      WHERE process_run_date = :processRunDate
    outliers_query: |
      SELECT tenor_name, contributor, rate
      FROM tb_term_mibor_outliers
      WHERE process_run_date = :processRunDate
    scrutiny_data_query: |
      SELECT tenor_name, scrutiny_rate
      FROM tb_term_mibor
      WHERE process_run_date = :processRunDate
    final_output_query: |
      SELECT tenor_name, rate AS published_rate
      FROM tb_term_mibor_published
      WHERE process_run_date = :processRunDate

  pipeline:
    type: "dataset_comparison"
    stages:
      - stage_name: "raw_data"
        excel_source: "poll_data_submissions"
        db_source: "raw_data"
        column_mapping:
          tenor: "tenor_name"
        validations:
          - type: "count_match"
          - type: "value_match"
            key_columns: ["tenor_name", "contributor"]
            columns: ["rate"]
            params:
              tolerance: 0.0

      - stage_name: "outliers"
        excel_source: "outliers_flagged_points"
        db_source: "outliers"
        column_mapping:
          tenor: "tenor_name"
        validations:
          - type: "count_match"
          - type: "value_match"
            key_columns: ["tenor_name", "contributor"]
            columns: ["rate"]

      - stage_name: "retained_data"
        excel_source: "retained_data_exclusions"
        db_source: "scrutiny_data"
        column_mapping:
          tenor: "tenor_name"
          rate: "scrutiny_rate"
        validations:
          - type: "count_match"
          - type: "value_match"
            key_columns: ["tenor_name"]
            columns: ["scrutiny_rate"]

      - stage_name: "final_output"
        excel_source: "final_output_rates"
        db_source: "final_output"
        column_mapping:
          tenor: "tenor_name"
          rate: "published_rate"
        validations:
          - type: "count_match"
          - type: "value_match"
            key_columns: ["tenor_name"]
            columns: ["published_rate"]

  validation_rules:
    rate_decimal_precision: 2
    default_tolerance: 0.0
```

---

## 6) Column/Header Handling Rules

### If Excel header names differ from DB
Use `column_mapping`:
```yaml
column_mapping:
  "TENOR": "tenor_name"
  "BANK NAME": "contributor"
  "VALUE": "rate"
```

### If Excel has no headers (`has_header: false`)
Excel reader generates positional columns (`col_0`, `col_1`, `col_2`, ...)
Map them explicitly:
```yaml
column_mapping:
  "col_0": "tenor_name"
  "col_1": "contributor"
  "col_2": "rate"
```

### If some columns are missing
- Framework compares only mapped columns
- Missing key/value columns appear as mismatch or missing-record signals in stage output
- LLM uses those signals for diagnosis

---

## 7) Agent Output Expectations

### When everything matches
- Decision: `ALL_OK`
- Short summary only

### When mismatch exists
- Decision: `DEEP_ANALYSIS`
- Stage-by-stage status (PASS/FAIL/WARNING)
- Mismatch details (record gaps/value differences)
- LLM diagnosis with evidence and probable impact path

---

## 8) End User Onboarding Checklist (New Benchmark)

1. Add `db_queries` for all required datasets
2. Configure `working_file` extraction with stable `table_name` keys
3. Define `pipeline.stages` mapping Excel↔DB datasets
4. Add `column_mapping` for non-identical headers
5. Keep `validation_rules` comparison-focused (`rate_decimal_precision`, `default_tolerance`)
6. Add benchmark knowledge doc (`benchmark_id.md`) for domain-specific diagnosis context

---

## 9) Notes on Custom Benchmarks (20% Deviations)

If a benchmark does not fit standard stage pattern:
- Keep same framework
- Add custom stage and custom validation type as needed
- Avoid changing base pipeline behavior unless necessary

This keeps 80% benchmarks config-only and limits code customization to true exceptions.
