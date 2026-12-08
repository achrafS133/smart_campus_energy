"""
pipeline_2_ai/scripts/drift_retrain_loop.py

Closed-loop, drift-triggered retraining for the UM6P campus forecast model.

Flow:
    1. Poll the serving API `/drift` endpoint for the current PSI status.
    2. If drift is `significant` (or --force), run the retraining chain:
         train_um6p_forecast.py  ->  train_um6p_anomaly.py
         ->  build_drift_baseline.py  ->  register_um6p_model.py
    3. Otherwise, report and exit cleanly (no action).

This is deliberately a *manual/cron-friendly* script (not a daemon): CI, a
scheduled job, or an operator can run it. It keeps the human/gate in the loop
while automating the mechanical retrain → rebuild baseline → re-register steps.

Optional alerting: set SLACK_WEBHOOK_URL (Slack/Teams/Discord incoming webhook)
to receive a message when drift is detected and when the retrain chain finishes.
Alerting is best-effort and never crashes the loop.

Usage (from apps/ml-api):
    python pipeline_2_ai/scripts/drift_retrain_loop.py
    python pipeline_2_ai/scripts/drift_retrain_loop.py --force
    python pipeline_2_ai/scripts/drift_retrain_loop.py --dry-run
    python pipeline_2_ai/scripts/drift_retrain_loop.py --api-url http://localhost:8000 --threshold 0.25

Exit codes:
    0  no drift (no action) OR retrain chain succeeded
    2  drift detected but --dry-run (retrain skipped)
    3  drift monitor unavailable / API unreachable
    1  a retrain step failed
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from loguru import logger

PROJECT = Path(__file__).resolve().parents[2]

# Optional Slack/Teams/Discord incoming-webhook alerting (no-op if unset).
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "").strip()

# Optional GitLab pipeline trigger (on-demand closed-loop).
GITLAB_URL = os.getenv("GITLAB_URL", "https://gitlab.com").rstrip("/")
GITLAB_PROJECT_ID = os.getenv("GITLAB_PROJECT_ID", "").strip()
GITLAB_TRIGGER_TOKEN = os.getenv("GITLAB_TRIGGER_TOKEN", "").strip()
GITLAB_REF = os.getenv("GITLAB_TRIGGER_REF", "master").strip() or "master"


def notify(text: str) -> None:
    """POST a plain-text message to the configured webhook. Best-effort."""
    if not SLACK_WEBHOOK_URL:
        return
    try:
        body = json.dumps({"text": text}).encode("utf-8")
        req = urllib.request.Request(
            SLACK_WEBHOOK_URL, data=body, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=8):  # noqa: S310
            logger.info("Slack/webhook alert sent.")
    except Exception as exc:  # noqa: BLE001 - alerting must never crash the loop
        logger.warning("Webhook alert failed: {}", exc)


def trigger_gitlab_pipeline(*, force: bool = False) -> dict | None:
    """Trigger a GitLab CI pipeline via Trigger API. Returns JSON or None."""
    if not GITLAB_PROJECT_ID or not GITLAB_TRIGGER_TOKEN:
        logger.info("GitLab trigger skipped (GITLAB_PROJECT_ID / GITLAB_TRIGGER_TOKEN unset).")
        return None
    url = f"{GITLAB_URL}/api/v4/projects/{GITLAB_PROJECT_ID}/trigger/pipeline"
    payload = {
        "token": GITLAB_TRIGGER_TOKEN,
        "ref": GITLAB_REF,
        "variables[SCHEDULE_TASK]": "drift-retrain",
        "variables[FORCE_RETRAIN]": "true" if force else "false",
    }
    try:
        body = urllib.parse.urlencode(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310
            data = json.loads(resp.read().decode("utf-8"))
            logger.success(
                "GitLab pipeline triggered: id={} web_url={}",
                data.get("id"),
                data.get("web_url"),
            )
            return data
    except Exception as exc:  # noqa: BLE001
        logger.warning("GitLab trigger failed: {}", exc)
        return None


def push_mlops_status(api_url: str, state: str, message: str = "", reason: str = "") -> None:
    """Best-effort update of serving /mlops/status for OMEGA node coloring."""
    url = api_url.rstrip("/") + "/mlops/status"
    try:
        body = json.dumps(
            {"state": state, "message": message, "reason": reason, "source": "drift_retrain_loop"}
        ).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, method="POST", headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=5):  # noqa: S310
            logger.info("MLOps status → {}", state)
    except Exception as exc:  # noqa: BLE001
        logger.debug("MLOps status update skipped: {}", exc)

RETRAIN_CHAIN = [
    ("Forecast training", "pipeline_2_ai/training/train_um6p_forecast.py"),
    ("Anomaly training", "pipeline_2_ai/training/train_um6p_anomaly.py"),
    ("Drift baseline rebuild", "pipeline_2_ai/scripts/build_drift_baseline.py"),
    ("MLflow registration", "pipeline_2_ai/scripts/register_um6p_model.py"),
]


def fetch_drift(api_url: str, timeout: float = 5.0) -> dict | None:
    """Return the /drift summary, or None if unavailable/unreachable."""
    url = api_url.rstrip("/") + "/drift"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # 503 = drift monitor not enabled (ASHRAE mode or no baseline yet).
        logger.warning("Drift endpoint HTTP {} ({})", exc.code, url)
        return None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
        logger.warning("Drift endpoint unreachable: {}", exc)
        return None


def run_step(label: str, script: str) -> int:
    logger.info("▶  {} ({})", label, script)
    proc = subprocess.run([sys.executable, script], cwd=PROJECT)
    return proc.returncode


def run_retrain_chain() -> int:
    logger.info("═══ Retrain chain starting ═══")
    for label, script in RETRAIN_CHAIN:
        rc = run_step(label, script)
        # register_um6p_model.py returns 4 = challenger regressed, promotion
        # blocked. That's a valid, non-fatal outcome: champion stays live.
        if rc == 4 and "register" in script:
            logger.warning(
                "⚠ {} — challenger regressed, promotion BLOCKED. Champion kept in Production.",
                label,
            )
            logger.success("═══ Retrain chain complete — model retrained, champion retained ═══")
            return 0
        if rc != 0:
            logger.error("✗ {} failed (code {})", label, rc)
            return 1
        logger.success("✓ {}", label)
    logger.success("═══ Retrain chain complete — new model promoted to Production ═══")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Drift-triggered retrain loop (UM6P)")
    parser.add_argument("--api-url", default="http://localhost:8000", help="serving base URL")
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.25,
        help="max PSI at/above which retraining triggers (default 0.25 = significant)",
    )
    parser.add_argument("--force", action="store_true", help="retrain regardless of drift")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report drift but do not retrain (exit 2 if drift detected)",
    )
    parser.add_argument(
        "--gitlab-only",
        action="store_true",
        help="trigger GitLab pipeline instead of running the local retrain chain",
    )
    args = parser.parse_args()

    if args.force and args.gitlab_only:
        logger.warning("--force + --gitlab-only: triggering remote pipeline.")
        notify(":rocket: *UM6P force retrain* — triggering GitLab pipeline…")
        push_mlops_status(args.api_url, "running", "GitLab pipeline triggered", "force")
        data = trigger_gitlab_pipeline(force=True)
        if data:
            push_mlops_status(args.api_url, "running", f"GitLab pipeline #{data.get('id')}", "gitlab")
            return 0
        push_mlops_status(args.api_url, "failed", "GitLab trigger failed", "gitlab")
        return 1

    if args.force:
        logger.warning("--force set: skipping drift check, retraining unconditionally.")
        notify(":rocket: *UM6P force retrain* — local chain starting…")
        push_mlops_status(args.api_url, "running", "Force retrain started", "force")
        rc = run_retrain_chain()
        if rc == 0:
            push_mlops_status(args.api_url, "success", "Force retrain completed", "force")
            notify(":white_check_mark: *UM6P force retrain finished*.")
        else:
            push_mlops_status(args.api_url, "failed", "Force retrain failed", "force")
            notify(":x: *UM6P force retrain FAILED*.")
        return rc

    summary = fetch_drift(args.api_url)
    if summary is None:
        logger.error(
            "Cannot read drift status. Is the UM6P API up with a baseline? "
            "(MODEL_KIND=um6p + um6p_drift_baseline.json)"
        )
        return 3

    status = summary.get("overall_status", "insufficient_data")
    max_psi = float(summary.get("max_psi", 0.0))
    n_feats = len(summary.get("features", {}))
    logger.info(
        "Drift status: {} | max_psi={:.4f} | features_reporting={}",
        status,
        max_psi,
        n_feats,
    )

    if status == "insufficient_data":
        logger.info("Not enough live samples yet — no action.")
        return 0

    drift_detected = status == "significant" or max_psi >= args.threshold
    if not drift_detected:
        logger.success("No significant drift (max_psi {:.4f} < {}). No action.", max_psi, args.threshold)
        return 0

    logger.warning("Significant drift detected (max_psi={:.4f} ≥ {}).", max_psi, args.threshold)
    # Show which features drifted, for the operator / logs.
    drifted = []
    for feat, sc in summary.get("features", {}).items():
        if sc.get("status") != "none":
            logger.warning("  drift[{}] psi={} status={}", feat, sc.get("psi"), sc.get("status"))
            drifted.append(f"{feat} (PSI {sc.get('psi')}, {sc.get('status')})")

    feat_lines = "\n".join(f"• {d}" for d in drifted) or "• (details unavailable)"
    alert = (
        f":rotating_light: *UM6P drift detected* — max PSI `{max_psi:.4f}` ≥ `{args.threshold}`\n"
        f"API: {args.api_url}\n{feat_lines}"
    )

    if args.dry_run:
        logger.info("--dry-run set: retrain skipped. Run without --dry-run to execute.")
        notify(alert + "\n_Mode: dry-run — no retraining triggered._")
        return 2

    # Always attempt Slack + optional GitLab trigger when drift fires.
    notify(alert + "\n_Triggering retrain chain…_")
    gitlab_data = trigger_gitlab_pipeline(force=False)
    if gitlab_data:
        notify(
            f":gitlab: GitLab pipeline triggered — "
            f"#{gitlab_data.get('id')} · {gitlab_data.get('web_url', '')}"
        )

    if args.gitlab_only:
        push_mlops_status(args.api_url, "running", "GitLab-only retrain triggered", "drift")
        return 0 if gitlab_data else 1

    push_mlops_status(args.api_url, "running", "Drift-triggered retrain started", "drift")
    rc = run_retrain_chain()
    if rc == 0:
        push_mlops_status(args.api_url, "success", "Drift retrain completed", "drift")
        notify(
            ":white_check_mark: *UM6P retrain chain finished* — "
            "model retrained (check MLflow for promotion/champion status)."
        )
    else:
        push_mlops_status(args.api_url, "failed", "Drift retrain failed", "drift")
        notify(":x: *UM6P retrain chain FAILED* — a step returned non-zero. Check CI logs.")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
