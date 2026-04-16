import logging
from datetime import datetime, date
import yaml

from benchmarks.rca.evaluators.tools.llm_analyzer import analyze_with_llm
from benchmarks.rca.evaluators.tools.excel_reader import read_excel_workfile, extract_table_data
from benchmarks.rca.evaluators.tools.knowledge_retriever import retrieve_knowledge
from benchmarks.rca.evaluators.tools.db_data_extractor import extract_db_data
from benchmarks.rca.evaluators.tools.data_validator import (
    validate_preflight, validate_recon, validate_pipeline_stage
)
from benchmarks.rca.evaluators.tools.prompt_builder import build_structured_prompt

logger = logging.getLogger(__name__)


# ============================
# CONFIG LOADER
# ============================
def load_pipeline_config(path):
    with open(path, "r") as f:
        return yaml.safe_load(f)


# ============================
# MAIN ENGINE
# ============================
def evaluate_rca_benchmark(
    benchmark_id: str,
    target_date: str,
    pm_context: dict = None,
    bypass_short_circuit: bool = False,
):

    if not target_date:
        raise ValueError("target_date is mandatory")

    try:
        target_date_obj = datetime.strptime(target_date, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("target_date must be YYYY-MM-DD")

    if target_date_obj > date.today():
        return {
            "benchmark": benchmark_id,
            "date": target_date,
            "status": "ABORTED",
            "reason": "Future date not allowed"
        }

    # ============================
    # LOAD CONFIG
    # ============================
    config = load_pipeline_config(f"config/{benchmark_id}.yaml")
    rca_cfg = config.get("rca", {})

    if not rca_cfg.get("enabled", False):
        return {"status": "DISABLED"}

    # ============================
    # PHASE 1: PREFLIGHT (SIMPLIFIED)
    # ============================
    logger.info("Phase 1: Preflight (standalone mode)")

    knowledge_hub = {
        "benchmark_id": benchmark_id,
        "date": target_date,
        "recon_data": []
    }

    preflight_results = validate_preflight(knowledge_hub)

    if preflight_results["overall_status"] == "FAIL":
        return {
            "status": "ABORTED",
            "reason": "Preflight failed",
            "details": preflight_results
        }

    # ============================
    # PHASE 2: RECON
    # ============================
    validation_rules = rca_cfg.get("validation_rules", {})
    recon_results = validate_recon(knowledge_hub, validation_rules)

    if recon_results["decision"] == "SHORT_CIRCUIT" and not bypass_short_circuit:
        logger.info("Short-circuit: no issues detected")

        prompt = build_structured_prompt(
            benchmark_id=benchmark_id,
            target_date=target_date,
            preflight_results=preflight_results,
            recon_results=recon_results,
            knowledge_hub=knowledge_hub,
            excel_data={},
            db_data={},
            validation_results={},
            llm_cfg=rca_cfg.get("llm_integration", {}),
            knowledge_docs=[],
        )

        llm_analysis = analyze_with_llm(prompt, rca_cfg.get("llm_integration", {}))

        return {
            "status": "COMPLETED",
            "decision": "ALL_OK",
            "llm_analysis": llm_analysis
        }

    # ============================
    # PHASE 3: VALIDATION
    # ============================
    logger.info("Phase 3: Deep validation")

    pipeline_cfg = rca_cfg.get("pipeline", {})
    stage_cfgs = pipeline_cfg.get("stages", [])

    # Excel
    working_file_cfg = rca_cfg.get("working_file")
    excel_result = read_excel_workfile(working_file_cfg, target_date=target_date)
    excel_data = extract_table_data(excel_result)

    # DB
    conn_cfg = config.get("db_defaults", {}).get("conn", {})
    db_data = extract_db_data(benchmark_id, target_date, rca_cfg, conn_cfg)

    validation_results = {}

    for stage_cfg in stage_cfgs:
        stage_name = stage_cfg.get("stage_name", "stage")

        validation_results[stage_name] = validate_pipeline_stage(
            stage_cfg,
            excel_data,
            db_data,
            validation_rules
        )

    # ============================
    # PHASE 4: LLM
    # ============================
    logger.info("Phase 4: LLM reasoning")

    knowledge_docs = retrieve_knowledge(
        query=f"RCA for {benchmark_id}",
        collection=rca_cfg.get("knowledge", {}).get("qdrant_collection"),
        benchmark_id=benchmark_id
    )

    prompt = build_structured_prompt(
        benchmark_id=benchmark_id,
        target_date=target_date,
        preflight_results=preflight_results,
        recon_results=recon_results,
        knowledge_hub=knowledge_hub,
        excel_data=excel_data,
        db_data=db_data,
        validation_results=validation_results,
        llm_cfg=rca_cfg.get("llm_integration", {}),
        pipeline_cfg=pipeline_cfg,
        knowledge_docs=knowledge_docs,
    )

    llm_analysis = analyze_with_llm(prompt, rca_cfg.get("llm_integration", {}))

    # ============================
    # FINAL OUTPUT
    # ============================
    return {
        "status": "COMPLETED",
        "decision": "DEEP_ANALYSIS",
        "validation_results": validation_results,
        "llm_analysis": llm_analysis
    }