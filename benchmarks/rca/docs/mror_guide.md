# MROR RCA - End User Configuration Guide

---

## 1) RCA Agent Goal

The RCA agent is a **comparison and diagnosis agent**.

It does **not** recompute benchmark methodology. Instead, it:

1. Collects status from PM checks (`file_check`, `db_check`, `recon_check`)
2. Extracts datasets from Excel working file and DB queries
3. Compares stage datasets based on YAML configuration
4. Identifies where mismatch starts (stage-level detection)
5. Uses LLM to explain root cause using evidence + MROR knowledge

---

## 2) Process Flow (What the Agent Does)

### Phase 1: Preflight

* Validate system availability and data presence
* Abort only on critical failure

---

### Phase 2: Recon Gate

* Compare published vs scrutiny rates
* If all `diff == 0` → return `ALL_OK`
* Else → run deep RCA

---

### Phase 3: Stage Comparisons (Config-Driven)

Stages executed in order:

FINAL_OUTPUT
→ RETAINED_DATA
→ OUTLIERS
→ RANGE
→ POLL_DATA

For each stage:

* Extract Excel dataset (`excel_source`)
* Extract DB dataset (`db_source`)
* Apply `column_mapping`
* Run validations:

  * `count_match`
  * `value_match`

---

### Phase 4: LLM Diagnosis

LLM receives:

* stage outputs
* mismatch evidence
* MROR knowledge

LLM explains:

* failure stage
* root cause
* impact path

---

## 3) Configuration Contract

Framework controlled via YAML.

### 3.1 `db_queries`

* One query per dataset
* Keys map to `db_source`

---

### 3.2 `working_file`

* Each Excel table must define `table_name`
* Used as `excel_source`

---

### 3.3 `pipeline.stages`

Each stage defines:

* stage_name
* excel_source
* db_source
* column_mapping
* validations

---

### 3.4 `validation_rules`

Keep only:

* rate_decimal_precision
* default_tolerance

---

## 4) MROR Stage Pattern

MROR follows a **linear pipeline**:

RAW DATA (POLL_DATA)
→ PRE-OUTLIERS (RANGE)
→ OUTLIERS
→ RETAINED_DATA
→ FINAL_OUTPUT

---

## 5) Column Mapping Rules

Excel → DB mapping:

TENOR → tenor
Yield → yield
Repo Benchmark Rate → rate

---

## 6) Validation Types

* `count_match` → row count comparison
* `value_match` → value comparison

---

## 7) Agent Output

### ALL_OK

* No mismatch

### DEEP_ANALYSIS

* Stage-level mismatch
* Root cause explanation

---

## 8) End User Checklist

Before running:

* Data exists in DB
* Excel file present
* Sheet names match
* Column mappings correct

---

## 9) MROR Specific Rules

* Use **tenor** as key column
* Apply correct flags:

  * `outlier`
  * `working_data`
* Handle rounding tolerance (0.01 recommended)

---

## Final Note

MROR is a **simple linear benchmark** compared to others.

Focus on:
👉 correct filtering
👉 stage alignment
👉 evidence-based RCA
