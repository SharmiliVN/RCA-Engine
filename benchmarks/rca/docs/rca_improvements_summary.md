# RCA Framework Improvements - Internal Summary

## Date: March 10, 2026
## Scope: Comparison-Only, YAML-Driven RCA Framework

---

## 1. Executive Summary

The RCA system is now aligned to a strict principle:

- **RCA is a comparison + diagnosis workflow**
- **RCA is not a benchmark computation engine**

The implementation now uses benchmark YAML as the primary control plane:
- `rca.db_queries` defines DB datasets
- `rca.working_file` defines Excel datasets
- `rca.pipeline.stages` defines stage sequence and comparison logic
- `rca.validation_rules` provides generic comparison controls only

This makes the framework reusable across benchmarks where the flow is similar.

---

## 2. What Changed (Architecture Delta)

### Before
- Hardcoded validation layers in code
- Benchmark-specific assumptions embedded in validator logic
- Mix of comparison checks and computation-like checks
- Difficult to onboard new benchmarks without code edits

### After
- Generic stage validator (`validate_pipeline_stage`) driven by YAML
- Dynamic DB query extraction keyed by config
- Stage-by-stage comparison with `count_match` and `value_match`
- Flexible column mapping for header mismatches and no-header sheets
- LLM receives structured mismatch evidence for diagnosis

---

## 3. Current Runtime Flow

### Phase 1 - Preflight
- `file_check`, `db_check`, `recon_check` acquisition
- Critical fail handling remains unchanged

### Phase 2 - Recon Gate
- If all recon `diff == 0` => short-circuit (`ALL_OK`)
- If any recon `diff != 0` => deep stage comparison

### Phase 3 - Stage Comparisons (YAML-driven)
For each stage in `rca.pipeline.stages`:
1. Read Excel dataset (`excel_source`)
2. Read DB dataset (`db_source`)
3. Apply `column_mapping`
4. Execute configured validations

### Phase 4 - LLM Diagnosis
- LLM sees stage-level outcomes and mismatch evidence
- Produces root-cause explanation and actionable recommendations

---

## 4. Configuration Contract

### Required Inputs
1. `rca.db_queries`
2. `rca.working_file` with stable `table_name` keys
3. `rca.pipeline.stages`
4. `rca.validation_rules`

### Key Mapping Rule
- `db_source` references the query key output name
- Query keys may be defined as either:
  - `raw_data` (direct)
  - `raw_data_query` (suffix stripped to `raw_data`)

### Validation Rules (comparison-focused)
Use only generic controls:
- `rate_decimal_precision`
- `default_tolerance`

Avoid benchmark computation rules in RCA config unless a benchmark explicitly requires custom stage logic.

---

## 5. Header and Column Handling

### Case A: Header names differ
Use `column_mapping` to normalize:
- Excel header -> canonical field used in comparison

### Case B: No Excel header (`has_header: false`)
Excel parser generates positional keys (`col_0`, `col_1`, ...)
Map positions via `column_mapping`.

### Case C: Missing columns
Comparison runs on available mapped fields.
Missing keys surface as mismatch or missing-record diagnostics.

---

## 6. Validation Types in Active Use

### `count_match`
- Compares row counts between Excel and DB datasets
- Useful for missing/extra rows and stage-level drift

### `value_match`
- Compares configured value columns using key columns
- Supports tolerance and precision controls
- Produces mismatch and missing-record details

---

## 7. File-Level Change Summary

### Updated Runtime Components
- `benchmarks/rca/evaluators/rca_decision_engine.py`
  - Runs configured pipeline stages dynamically
  - Removes hardcoded layer execution

- `benchmarks/rca/evaluators/tools/data_validator.py`
  - Adds generic `validate_pipeline_stage`
  - Implements configurable validation execution
  - Honors `rate_decimal_precision` and `default_tolerance`

- `benchmarks/rca/evaluators/tools/db_data_extractor.py`
  - Executes all configured db queries dynamically
  - Supports `_query` suffix normalization

- `benchmarks/rca/evaluators/tools/prompt_builder.py`
  - Renders stage-driven validation summaries for LLM prompts

### Updated Documentation
- `benchmarks/rca/docs/term_mibor_rca_guide.md` (end-user aligned)
- `benchmarks/rca/docs/QUICK_REFERENCE.md` (quick config aligned)
- `benchmarks/rca/docs/rca_improvements_summary.md` (this file)

---

## 8. Framework Readiness Assessment

### Suitable for 80% benchmark onboarding
For benchmarks with similar multi-stage datasets (raw -> intermediate -> final), onboarding is now largely config-only:
1. Configure DB queries
2. Configure Excel extraction
3. Configure stage mappings and validations
4. Add benchmark knowledge documentation

### For 20% custom benchmarks
Keep base framework unchanged and add:
- custom stage definitions
- optional custom validation type (if needed)

---

## 9. Testing Guidance (Internal)

### Must Validate Per Benchmark
1. `excel_source` names resolve to extracted tables
2. `db_source` names resolve from configured queries
3. `column_mapping` covers key/value comparison fields
4. `value_match` keys uniquely identify records per stage
5. Recon short-circuit works on known no-mismatch dates

### Recommended Smoke Test Set
- One ALL_OK date
- One discrepancy date with known mismatch origin
- One date with partial source issues (e.g., VPN/file_check tolerance)

---

## 10. Open Considerations

- Add formal schema validation for `rca.pipeline.stages` (future hardening)
- Add optional stage-level severity/priority tags for LLM/reporting
- Add test utility endpoint to inspect stage-by-stage normalized rows

---

## 11. Conclusion

The RCA framework is now consistent with the intended operating model:
- comparison-centric,
- stage-configurable,
- documentation-driven diagnosis,
- and reusable for most benchmark families with minimal code changes.
