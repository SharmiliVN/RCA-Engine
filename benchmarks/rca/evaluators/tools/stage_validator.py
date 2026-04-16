import logging
from datetime import datetime, date
import yaml

from benchmarks.rca.evaluators.tools.excel_reader import read_excel_workfile
from benchmarks.rca.evaluators.tools.db_data_extractor import extract_db_data
from benchmarks.rca.evaluators.tools.data_validator import validate_pipeline_stage

logger = logging.getLogger(__name__)


# ✅ FIX: proper config loader
def load_pipeline_config(path):
    with open(path, "r") as f:
        return yaml.safe_load(f)


def validate_stages_independently(benchmark_id: str, target_date: str):

    result = {
        "status": "FAILED",
        "benchmark": benchmark_id,
        "date": target_date,
        "stage_count": 0,
        "stages": {},
        "excel_data_summary": {},
        "db_data_summary": {},
        "errors": []
    }

    try:
        # ✅ Validate date
        try:
            target_date_obj = datetime.strptime(target_date, "%Y-%m-%d").date()
        except ValueError:
            error_msg = "target_date must be in YYYY-MM-DD format"
            logger.error(error_msg)
            result["errors"].append(error_msg)
            return result

        if target_date_obj > date.today():
            error_msg = "Cannot validate stages for a future date"
            logger.error(error_msg)
            result["errors"].append(error_msg)
            return result

        # ✅ FIX: load YAML correctly
        logger.info(f"Loading config for {benchmark_id}")
        config = load_pipeline_config(f"config/{benchmark_id}.yaml")

        rca_cfg = config.get("rca", {})

        if not rca_cfg:
            result["errors"].append("Missing RCA config")
            return result

        if not rca_cfg.get("enabled", False):
            result["errors"].append("RCA disabled")
            return result

        # ============================
        # STAGES
        # ============================
        pipeline_cfg = rca_cfg.get("pipeline", {})
        stage_cfgs = pipeline_cfg.get("stages", [])

        if not stage_cfgs:
            result["errors"].append("No stages configured")
            return result

        result["stage_count"] = len(stage_cfgs)

        # ============================
        # EXCEL
        # ============================
        working_file_cfg = rca_cfg.get("working_file")

        excel_result = read_excel_workfile(
            working_file_cfg,
            target_date=target_date
        )

        excel_data = {}

        if isinstance(excel_result, dict) and "sheets" in excel_result:
            for sheet in excel_result["sheets"].values():
                for table in sheet.get("tables", []):
                    excel_data[table["table_name"]] = table.get("data", [])

        result["excel_data_summary"] = {
            k: len(v) for k, v in excel_data.items()
        }

        # ============================
        # DB
        # ============================
        conn_cfg = config.get("db_defaults", {}).get("conn", {})

        db_data = extract_db_data(
            benchmark_id,
            target_date,
            rca_cfg,
            conn_cfg
        )

        result["db_data_summary"] = {
            k: len(v) for k, v in db_data.items()
        }

        # ============================
        # VALIDATION
        # ============================
        validation_rules = rca_cfg.get("validation_rules", {})

        for stage_cfg in stage_cfgs:
            stage_name = stage_cfg.get("stage_name", "stage")

            try:
                stage_result = validate_pipeline_stage(
                    stage_cfg,
                    excel_data,
                    db_data,
                    validation_rules
                )

                result["stages"][stage_name] = stage_result

            except Exception as e:
                result["stages"][stage_name] = {
                    "status": "ERROR",
                    "message": str(e)
                }

        # ============================
        # FINAL STATUS
        # ============================
        statuses = [
            s.get("status") for s in result["stages"].values()
        ]

        if all(s == "PASS" for s in statuses):
            result["status"] = "SUCCESS"
        elif "ERROR" in statuses:
            result["status"] = "FAILED"
        else:
            result["status"] = "PARTIAL"

    except Exception as e:
        result["errors"].append(str(e))

    return result