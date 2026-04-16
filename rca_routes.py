from fastapi import APIRouter
from benchmarks.rca.evaluators.rca_decision_engine import evaluate_rca_benchmark

router = APIRouter(prefix="/rca", tags=["RCA"])


@router.get("/run/{pipeline_id}")
def run_rca(pipeline_id: str, date: str = "2024-01-01"):
    """
    Run RCA for a given pipeline
    Example:
    /rca/run/mror?date=2024-01-01
    """
    return evaluate_rca_benchmark(
        benchmark_id=pipeline_id,
        target_date=date
    )