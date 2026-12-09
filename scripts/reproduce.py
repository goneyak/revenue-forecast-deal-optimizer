"""Run the corrected pipeline and capture reproducibility evidence."""
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
EVIDENCE = OUT / "reproduction"
COMMANDS = [
    ["-m", "unittest", "discover", "-s", "tests", "-v"],
    ["rebuild_xgboost_pipeline/build_features.py"],
    ["rebuild_xgboost_pipeline/backtest.py", "--target", "Revenue"],
    ["rebuild_xgboost_pipeline/forecast_30d.py", "--target", "Revenue"],
    ["rebuild_xgboost_pipeline/deal_recommendations.py", "--target", "Revenue"],
    ["rebuild_xgboost_pipeline/deal_scheduling_recommender.py", "--target", "Revenue"],
    ["evaluation/benchmark.py"],
    ["evaluation/paired_analysis.py"],
    ["evaluation/scenario_sensitivity.py"],
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        env[key] = "2"
    env["PYTHONHASHSEED"] = "0"
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=normal"],
                                         cwd=ROOT, text=True).strip())
    manifest = {"commit": commit, "dirty_at_start": dirty, "python": platform.python_version(),
                "platform": platform.platform(), "architecture": platform.machine(),
                "input_sha256": digest(ROOT/"data/raw/synthetic_ecommerce_data.csv"),
                "lock_sha256": digest(ROOT/"requirements-linux-py311.lock.txt"),
                "thread_settings": {k: env[k] for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","PYTHONHASHSEED")},
                "commands": COMMANDS, "status": "started", "completed_commands": 0}
    def save():
        (EVIDENCE/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    save()
    (EVIDENCE/"environment.txt").write_text(subprocess.check_output(
        [sys.executable,"-m","pip","freeze"], cwd=ROOT, text=True))
    try:
        for i,args in enumerate(COMMANDS,1):
            print(f"[{i}/{len(COMMANDS)}] {' '.join(args)}", flush=True)
            subprocess.run([sys.executable,*args], cwd=ROOT, env=env, check=True)
            manifest["completed_commands"] = i
            save()
        paths = [
            "backtests/revenue/metrics.json",
            "forecasts/revenue/forecast_30d.csv",
            "evaluation/summary.csv",
            "evaluation/fold_metrics.csv",
            "evaluation/predictions.csv",
            "evaluation/fold_manifest.json",
            "evaluation/paired_analysis.json",
            "recommendations/revenue/metadata_v3.json",
            "recommendations/revenue/deal_candidates_v3_audit.csv",
            "recommendations/revenue/deal_recommendations_v3_full.csv",
            "recommendations/revenue/sensitivity_grid.csv",
            "recommendations/revenue/break_even_candidates.csv",
        ]
        manifest["output_sha256"] = {p:digest(OUT/p) for p in paths}
        manifest["status"] = "success"
    except Exception:
        manifest["status"] = "failed"
        raise
    finally:
        save()


if __name__ == "__main__":
    run()
