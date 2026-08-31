import json
import logging
from pathlib import Path
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api/v1/demo", tags=["Demo"])

ROOT = Path(__file__).resolve().parents[3]  # backend/app/api/v1/demo -> backend
RESULTS_DIR = ROOT / "results"
DOCS_DIR = ROOT / "docs"

logger = logging.getLogger(__name__)

@router.get("/summary")
def get_summary():
    """Return overall metrics from security_analysis.json or fallback to security_benchmark.json."""
    analysis_path = RESULTS_DIR / "security_analysis.json"
    benchmark_path = RESULTS_DIR / "security_benchmark.json"
    if analysis_path.is_file():
        with open(analysis_path, "r", encoding="utf-8") as f:
            return json.load(f)
    if benchmark_path.is_file():
        with open(benchmark_path, "r", encoding="utf-8") as f:
            return {"overall_metrics": json.load(f).get("summary", {})}
    raise HTTPException(status_code=404, detail="Benchmark data not found")

@router.get("/scenarios")
def get_scenarios():
    """Return the list of 34 benchmark scenarios."""
    path = RESULTS_DIR / "security_benchmark.json"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Benchmark file missing")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("scenarios", [])

@router.get("/performance")
def get_performance():
    """Return performance evaluation metrics (if present)."""
    path = RESULTS_DIR / "security_analysis.json"
    if path.is_file():
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "performance_evaluation" in data:
            return data["performance_evaluation"]
    # fallback static example
    return {
        "baseline": {"avg_ms": 0.02, "max_ms": 0.63},
        "protected": {"avg_ms": 17.8, "max_ms": 138.0},
        "overhead_percentage": 84538.1,
    }

@router.get("/doc/{name}")
def get_doc(name: str):
    """Return markdown content for threat_model, limitations, or research_paper."""
    mapping = {
        "threat_model": DOCS_DIR / "threat_model.md",
        "limitations": DOCS_DIR / "limitations.md",
        "research_paper": DOCS_DIR / "research_paper.md",
    }
    path = mapping.get(name)
    if not path or not path.is_file():
        raise HTTPException(status_code=404, detail="Document not found")
    return {"filename": path.name, "content": path.read_text(encoding="utf-8")}

# Export router
