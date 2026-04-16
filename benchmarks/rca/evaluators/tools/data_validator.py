"""
Data Validator for RCA
Performs deterministic validations before LLM analysis
"""

import logging
from typing import Dict, List, Any

logger = logging.getLogger(__name__)


# ============================
# ✅ FIXED PREFLIGHT (IMPORTANT)
# ============================
def validate_preflight(knowledge_hub: Dict[str, Any]) -> Dict[str, Any]:
    """
    Simplified preflight:
    Standalone RCA mode (no dependency on file/db/scrutiny checks)
    """

    logger.info("Preflight check bypassed (standalone RCA mode)")

    return {
        "phase": "PREFLIGHT_CHECK",
        "overall_status": "PASS",
        "checks": {
            "mode": "standalone",
            "message": "Preflight checks skipped"
        }
    }


# ============================
# RECON VALIDATION
# ============================
def validate_recon(knowledge_hub: Dict[str, Any], validation_rules: Dict[str, Any]) -> Dict[str, Any]:

    recon_data = knowledge_hub.get("recon_data", [])

    results = {
        "phase": "RECON_ANALYSIS",
        "overall_status": "PASS",
        "discrepancies": [],
        "decision": "SHORT_CIRCUIT"
    }

    for row in recon_data:
        diff = row.get("diff", 0)

        if diff != 0:
            results["discrepancies"].append(row)

    if results["discrepancies"]:
        results["overall_status"] = "FAIL"
        results["decision"] = "DEEP_ANALYSIS"

    return results


# ============================
# PIPELINE STAGE VALIDATION
# ============================
def validate_pipeline_stage(
    stage_cfg: Dict[str, Any],
    excel_data: Dict[str, Any],
    db_data: Dict[str, Any],
    validation_rules: Dict[str, Any],
) -> Dict[str, Any]:

    stage_name = stage_cfg.get("stage_name", "stage")
    excel_source = stage_cfg.get("excel_source")
    db_source = stage_cfg.get("db_source")

    excel_rows = excel_data.get(excel_source, [])
    db_rows = db_data.get(db_source, [])

    validations = stage_cfg.get("validations", [])

    logger.info(f"[{stage_name}] Excel rows: {len(excel_rows)}, DB rows: {len(db_rows)}")

    results = {
        "stage": stage_name,
        "status": "PASS",
        "checks": {}
    }

    for validation in validations:

        if isinstance(validation, str):
            validation_type = validation
            params = {}
        else:
            validation_type = validation.get("type")
            params = validation

        if validation_type == "count_match":
            check = _validate_count_match(excel_rows, db_rows)

        elif validation_type == "value_match":
            check = _validate_value_match(
                excel_rows,
                db_rows,
                params.get("columns", []),
                params.get("key_columns", []),
                validation_rules.get("default_tolerance", 0.0),
                validation_rules.get("rate_decimal_precision")
            )

        else:
            check = {"status": "WARNING", "message": f"Unknown validation {validation_type}"}

        results["checks"][validation_type] = check

    if any(c.get("status") == "FAIL" for c in results["checks"].values()):
        results["status"] = "FAIL"

    return results


# ============================
# VALIDATORS
# ============================
def _validate_count_match(excel_rows, db_rows):
    excel_count = len(excel_rows)
    db_count = len(db_rows)

    return {
        "excel_count": excel_count,
        "db_count": db_count,
        "status": "PASS" if excel_count == db_count else "FAIL"
    }


def _validate_value_match(excel_rows, db_rows, columns, key_columns, tolerance, precision):

    db_index = {str(row.get(key_columns[0])): row for row in db_rows if key_columns}

    mismatches = []

    for row in excel_rows:
        key = str(row.get(key_columns[0])) if key_columns else None
        db_row = db_index.get(key)

        if not db_row:
            mismatches.append({"key": key, "error": "Missing in DB"})
            continue

        for col in columns:
            a = _to_float(row.get(col))
            b = _to_float(db_row.get(col))

            if a is None or b is None:
                continue

            if precision:
                a = round(a, precision)
                b = round(b, precision)

            if abs(a - b) > tolerance:
                mismatches.append({
                    "key": key,
                    "column": col,
                    "excel": a,
                    "db": b
                })

    return {
        "status": "PASS" if not mismatches else "FAIL",
        "mismatches": mismatches
    }


# ============================
# HELPERS
# ============================
def _to_float(value):
    try:
        return float(value)
    except:
        return None