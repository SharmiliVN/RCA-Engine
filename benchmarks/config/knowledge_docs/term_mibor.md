# Term MIBOR Benchmark

## Benchmark Overview
FBIL Term MIBOR (Mumbai Interbank Outright Rate) is computed daily for the following tenors:
- 14 DAYS
- 1 MONTH
- 3 MONTHS

---

## System Computation Process Flow
1. Raw data files arrive in the pre-configured folder on the production server.
2. System uploads raw data and stores it in raw data tables with unprocessed status.
3. Term MIBOR benchmark data is processed for 3 tenors: 14 DAYS, 1 MONTH, 3 MONTHS.
4. Minimum 8 quotes are required per tenor for computation.
5. System computes Mean Rate and Standard Deviation for each tenor from available raw quotes.
6. System removes outliers for each tenor where:
   - rate > Mean Rate + (3 * Standard Deviation), or
   - rate < Mean Rate - (3 * Standard Deviation)
7. After outlier removal, system computes Mean Rate and Standard Deviation again.
   - The computed Mean Rate is the Term MIBOR for that tenor.

---

## RCA Process Flow for Term MIBOR
In production, scrutiny is computed in two systems:
- Primary system: Java application storing results in database
- Secondary system: Excel Macro generating working file output

The working file has stage-level sheets: raw data, pre-outliers, post-outliers, and final rates.
RCA compares Primary (DB) vs Secondary (Excel working file) data at each stage and generates analysis.

### RCA Steps (Current Decision Workflow)

#### Phase 1: Preflight Gate (Tool Health + Data Availability)
1. `file_check` verifies that expected raw file is available in configured location.
2. `scrutiny_check` verifies benchmark computation exists in primary application output.
3. `db_check` verifies publish status / DB availability for the day.
4. Preflight decision rules:
   - `scrutiny_check` and `db_check` are critical gates.
   - `file_check` may be tolerated if scrutiny and DB are both available (e.g., VPN/file access issue).
   - If critical checks fail, RCA is aborted.

#### Phase 2: Reconciliation Decision
5. `recon_check` compares Published vs Scrutiny rates tenor-wise.
6. Recon diff interpretation:
   - `diff = 0` for all rows means DB publish parity with DB scrutiny.
   - `diff != 0` indicates publish-vs-scrutiny discrepancy.
7. Decision routing:
   - Default: if all `diff=0`, RCA may short-circuit.
   - If `bypass_short_circuit=true`, force deep analysis even when recon is zero-diff.

#### Phase 3: Deep Validation (DB vs Excel Working File)
8. `read_excel_workfile` + parser extracts configured datasets from sheets:
   - FINAL_OUTPUT
   - RETAINED DATA
   - OUTLIERS
   - RANGE
   - POLL_DATA
9. `extract_db_data` fetches mapped DB datasets via configured queries.
10. Stage-wise comparison runs through `validate_pipeline_stage` using YAML config:
   - `column_mapping` aligns Excel headers to canonical names.
   - `count_match` validates record parity.
   - `value_match` validates keyed value parity with tolerance/precision.
11. Top-down stage diagnosis for Term MIBOR:
   - FINAL_OUTPUT -> POST_OUTLIERS -> OUTLIERS -> PRE_OUTLIERS
   - Goal is to identify earliest stage where mismatch starts.

#### Phase 4: Contextual RCA Reasoning
12. Knowledge retrieval:
   - Prefer Qdrant collection if available.
   - Fallback to benchmark-specific knowledge docs (`knowledge_docs/term_mibor.md`).
13. Prompt is constructed from:
   - preflight results
   - recon results
   - stage validation outputs
   - benchmark knowledge context
14. LLM must prioritize stage validation failures over recon parity for RCA conclusions.

#### Phase 5: RCA Evidence Reporting
15. Email/report output includes:
   - Execution summary
   - Reconciliation evidence (Published vs Scrutiny diff count)
   - Stage validation proof (PASS/FAIL by stage/check)
   - Stage evidence with concrete mismatch values
   - Knowledge evidence used for rationale

---

## RCA Functional Rules (Evidence-Oriented)
- Reconciliation parity (`diff = 0`) only confirms published value equals scrutiny value in DB context.
- Stage-wise DB vs Excel comparisons are required to identify source/stage mismatches.
- RCA must pinpoint exact mismatch stage using data comparisons across:
  - FINAL_OUTPUT
  - RETAINED DATA / post-outliers
  - OUTLIERS
  - RANGE / pre-outliers
  - POLL_DATA / raw data
