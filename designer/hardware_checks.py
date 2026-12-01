"""Offline physical-test checklist. Never contacts hardware or grants a release."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

STAGES = {
    "A": ["boot", "navigation", "live_values", "legacy_actions", "climate", "reconnect", "rollback_ready"],
    "B": ["boot", "navigation", "live_values", "legacy_actions", "climate", "reconnect", "visual_match"],
    "C": ["edited_position", "linked_touch", "climate", "navigation", "reconnect"],
    "D": ["catalog_metadata", "read_only", "toggle", "flow", "confirmed_state", "legacy_restore", "designer_closed"],
    "E": ["room_selection", "room_limits", "room_isolation", "rapid_room_switch", "reconnect", "rollback"],
    "F": ["generic_toggle", "stateless_button", "fixed_number", "enum_choice", "unavailable_target", "confirmed_state", "rollback"],
}
RESULTS = {"not_run", "pass", "fail", "not_applicable"}
# Only these individual checks may be skipped if the corresponding feature is
# absent in the chosen baseline. An entirely skipped stage is never a pass.
OPTIONAL = {("A", "climate"), ("B", "climate")}
PERF = ("navigation", "touch_feedback", "homey_confirmation")


def template():
    return {
        "format": "nspanel-physical-test", "version": 1,
        "environment": {k: "" for k in ("panel_model", "homey_model", "homey_version",
                                          "app_commit", "esphome_version", "test_date")},
        "stages": {
            s: {"tft_sha256": "", "checks": {c: {"result": "not_run", "note": ""} for c in checks}}
            for s, checks in STAGES.items()
        },
        "timings_ms": {
            s: {metric: [] for metric in PERF} for s in ("A", "B", "C", "D", "E", "F")
        },
    }


def assess(report):
    if not isinstance(report, dict) or report.get("format") != "nspanel-physical-test" or type(report.get("version")) is not int or report["version"] != 1:
        raise ValueError("Invalid report format")
    env = report.get("environment")
    if not isinstance(env, dict) or set(env) != set(template()["environment"]) or any(not isinstance(v, str) for v in env.values()):
        raise ValueError("Invalid environment")
    stages = report.get("stages")
    if not isinstance(stages, dict) or set(stages) != set(STAGES):
        raise ValueError("Invalid stage list")
    summary = {}
    blocked = False
    for s, names in STAGES.items():
        stage = stages[s]
        if not isinstance(stage, dict) or not isinstance(stage.get("checks"), dict) or set(stage["checks"]) != set(names):
            raise ValueError("Invalid checks for " + s)
        fingerprint = stage.get("tft_sha256")
        if not isinstance(fingerprint, str) or (fingerprint and not re.fullmatch(r"[a-fA-F0-9]{64}", fingerprint)):
            raise ValueError("Invalid TFT fingerprint for " + s)
        values = []
        for name, check in stage["checks"].items():
            if not isinstance(check, dict) or check.get("result") not in RESULTS or not isinstance(check.get("note"), str):
                raise ValueError("Invalid result for " + s + "/" + name)
            result = check["result"]
            if result == "not_applicable" and ((s, name) not in OPTIONAL or not check["note"].strip()):
                raise ValueError("Required check or missing skip reason: " + s + "/" + name)
            if result == "fail" and not check["note"].strip():
                raise ValueError("Record a failure note: " + s + "/" + name)
            values.append(result)
        if "fail" in values:
            state = "failed"
        elif blocked:
            state = "blocked_by_previous_stage"
        elif "not_run" in values or not fingerprint or not all(v.strip() for v in env.values()):
            state = "incomplete"
        else:
            state = "recorded_pass"
        summary[s] = state
        if state != "recorded_pass":
            blocked = True
    timings = report.get("timings_ms")
    if not isinstance(timings, dict) or set(timings) != set(STAGES):
        raise ValueError("Invalid timing stages")
    medians = {}
    for s, metrics in timings.items():
        if not isinstance(metrics, dict) or set(metrics) != set(PERF):
            raise ValueError("Invalid timing metrics")
        medians[s] = {}
        for name, samples in metrics.items():
            if not isinstance(samples, list) or len(samples) > 100 or any(type(v) not in (int, float) or not 0 <= v <= 600000 for v in samples):
                raise ValueError("Invalid timing samples")
            if samples:
                from statistics import median
                medians[s][name] = {"n": len(samples), "median_ms": median(samples), "max_ms": max(samples)}
    return {"stages": summary, "timings": medians,
            "all_required_checks_recorded_pass": not blocked,
            "hardware_verified_by_tool": False,
            "note": "User-recorded observations only. Timing data is descriptive; no automatic release approval."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("new", "check"):
        sub.add_parser(command).add_argument("report", type=Path)
    args = parser.parse_args()
    if args.command == "new":
        with args.report.open("x", encoding="utf-8") as stream:
            json.dump(template(), stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        print("Created blank report; no tests performed.")
    else:
        with args.report.open("rb") as stream:
            data = stream.read(1024 * 1024 + 1)
        if len(data) > 1024 * 1024:
            raise ValueError("Report too large")
        result = assess(json.loads(data))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result["all_required_checks_recorded_pass"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
