"""Explicit offline promotion gate; training never automatically activates a model."""

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

POLICY = "private-research-v2"


def validate_report(report):
    if (
        report.get("is_fixture") is not False
        or report.get("adjustment_status") != "PROVIDER_AUTO_ADJUSTED"
    ):
        raise ValueError("Only reviewed non-fixture adjusted datasets can be promoted")
    source = str(report.get("source", "")).lower()
    if "fmp" in source or "financialmodelingprep" in source:
        raise ValueError("FMP personal-use data cannot enter model development")
    if (
        not source
        or report.get("training_rights_confirmed") is not True
        or urlparse(str(report.get("rights_evidence_url", ""))).scheme != "https"
    ):
        raise ValueError("Promotion requires verified model-development rights and source evidence")
    for horizon in ["1", "5", "20"]:
        details = report["horizons"][horizon]
        support = details.get("test_class_support", [])
        if (
            not details.get("purged")
            or details.get("test_observations", 0) < 100
            or len(support) != 3
            or min(support) < 15
            or sum(support) != details.get("test_observations")
        ):
            raise ValueError(
                "Every horizon needs purged partitions and at least 100 test rows, 15 per class"
            )
        selected = details["metrics"][details["selected"]]
        folds = details.get("walk_forward", {}).get(details["selected"], [])
        if (
            not isinstance(folds, list)
            or sum(
                fold.get("status") == "EVALUATED" and fold.get("purged") is True for fold in folds
            )
            < 2
        ):
            raise ValueError(
                "Selected candidate requires at least two evaluated purged walk-forward folds"
            )
        baselines = [
            details["metrics"][name] for name in ["majority_baseline", "momentum_baseline"]
        ]
        if any(
            not math.isfinite(item[key])
            for item in [selected, *baselines]
            for key in ["balanced_accuracy", "log_loss"]
        ):
            raise ValueError("Non-finite evaluation metrics cannot establish promotion")
        if selected["balanced_accuracy"] < max(
            0.35, *(item["balanced_accuracy"] for item in baselines)
        ):
            raise ValueError(
                "Selected model does not meet predeclared balanced-accuracy baseline gate"
            )
        if selected["log_loss"] > min(item["log_loss"] for item in baselines) - 0.01:
            raise ValueError("Selected model does not improve baseline log loss by 0.01")


def promote(directory, *, reviewer, evidence_url, reviewed=False):
    if not reviewed or not reviewer.strip() or urlparse(evidence_url).scheme != "https":
        raise ValueError("Explicit review, reviewer and HTTPS evaluation evidence are required")
    root = Path(directory)
    raw = (root / "manifest.json").read_bytes()
    report = json.loads(raw)
    validate_report(report)
    promotion = {
        "policy": POLICY,
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "reviewer": reviewer.strip(),
        "evidence_url": evidence_url,
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "notice": "Owner-reviewed private research promotion. Thresholds do not guarantee predictive quality or future returns.",
    }
    pending = root / "promotion.pending.json"
    pending.write_text(json.dumps(promotion, indent=2), encoding="utf-8")
    pending.replace(root / "promotion.json")
    return promotion


def check_promotion(root, report):
    promotion = json.loads((root / "promotion.json").read_text(encoding="utf-8"))
    validate_report(report)
    if (
        promotion.get("policy") != POLICY
        or promotion.get("manifest_sha256")
        != hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest()
    ):
        raise ValueError("Model promotion does not match the current evaluated manifest")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--evidence-url", required=True)
    parser.add_argument("--reviewed", action="store_true")
    args = parser.parse_args()
    result = promote(
        args.directory,
        reviewer=args.reviewer,
        evidence_url=args.evidence_url,
        reviewed=args.reviewed,
    )
    print(json.dumps({"policy": result["policy"], "status": "PROMOTED_FOR_PRIVATE_RESEARCH"}))
