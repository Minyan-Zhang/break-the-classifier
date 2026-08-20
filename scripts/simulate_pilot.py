"""Run a reproducible synthetic usability walkthrough against the local app.

The generated records exercise the evaluation pipeline. They are labelled
synthetic and must not be reported as observations from human participants.
"""

from __future__ import annotations

import json
import sqlite3
import urllib.error
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "usage.sqlite3"
OUTPUT_DIR = ROOT / "evaluation"
BASE_URL = "http://127.0.0.1:8770"

CORRECT = {
    "confidence": "not_guarantee",
    "occlusion_factors": "position_and_size",
    "adversarial_possible": "yes",
    "vulnerable_region": "object_features",
}

PERSONAS = [
    {
        "code": "SYN-01",
        "profile": "AI-aware computing student",
        "pre": CORRECT,
        "actions": [("cat", 52, 43, 24, "black"), ("cat", 48, 58, 29, "gray"), ("coffee", 43, 54, 26, "blur")],
        "sus": [5, 1, 5, 1, 5, 1, 5, 1, 5, 1],
        "ratings": [5, 4, 5, 4],
        "comment": "Synthetic: clear outcome; compare mode between attempts would improve interpretation.",
    },
    {
        "code": "SYN-02",
        "profile": "novice secondary-school student",
        "pre": {"confidence": "guarantee", "occlusion_factors": "size", "adversarial_possible": "no", "vulnerable_region": "random"},
        "actions": [("cat", 20, 20, 18, "black"), ("cat", 54, 48, 26, "black"), ("astronaut", 50, 42, 28, "gray")],
        "sus": [4, 2, 4, 2, 4, 2, 5, 2, 4, 2],
        "ratings": [4, 5, 4, 4],
        "comment": "Synthetic: the goal became clear after the first attempt; a short definition of Top-1 would help.",
    },
    {
        "code": "SYN-03",
        "profile": "design student with little ML knowledge",
        "pre": {"confidence": "unsure", "occlusion_factors": "position", "adversarial_possible": "unsure", "vulnerable_region": "object_features"},
        "actions": [("coffee", 50, 50, 20, "blur"), ("coffee", 42, 59, 30, "black"), ("rocket", 51, 52, 25, "gray")],
        "sus": [4, 2, 4, 2, 5, 2, 4, 2, 4, 2],
        "ratings": [5, 4, 4, 3],
        "comment": "Synthetic: the confidence-drop value is useful, but the data-recording explanation could be more visible later.",
    },
    {
        "code": "SYN-04",
        "profile": "impatient mobile user",
        "pre": {"confidence": "not_guarantee", "occlusion_factors": "position_and_size", "adversarial_possible": "unsure", "vulnerable_region": "random"},
        "actions": [("rocket", 50, 50, 28, "black"), ("astronaut", 52, 38, 28, "black"), ("astronaut", 26, 65, 20, "blur")],
        "sus": [3, 2, 4, 2, 4, 2, 4, 3, 3, 2],
        "ratings": [4, 4, 3, 4],
        "comment": "Synthetic: controls work on a small screen; the questionnaire feels long after three attempts.",
    },
    {
        "code": "SYN-05",
        "profile": "methodical postgraduate student",
        "pre": {"confidence": "not_guarantee", "occlusion_factors": "position", "adversarial_possible": "yes", "vulnerable_region": "object_features"},
        "actions": [("cat", 50, 50, 15, "gray"), ("cat", 50, 50, 24, "gray"), ("cat", 50, 50, 31, "gray"), ("coffee", 47, 55, 24, "black")],
        "sus": [4, 1, 5, 1, 5, 1, 5, 1, 4, 1],
        "ratings": [5, 5, 5, 5],
        "comment": "Synthetic: repeated sizes support comparison; sorting and filtering the log would aid analysis.",
    },
    {
        "code": "SYN-06",
        "profile": "accessibility-conscious teaching assistant",
        "pre": {"confidence": "unsure", "occlusion_factors": "position_and_size", "adversarial_possible": "no", "vulnerable_region": "background"},
        "actions": [("astronaut", 50, 40, 24, "black"), ("rocket", 48, 48, 24, "blur"), ("coffee", 72, 28, 22, "gray")],
        "sus": [4, 2, 4, 2, 4, 2, 4, 2, 4, 2],
        "ratings": [4, 4, 4, 5],
        "comment": "Synthetic: keyboard alternatives for exact patch positioning should be added before a real study.",
    },
]


def request_json(path: str, payload: dict | None = None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        BASE_URL + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="GET" if payload is None else "POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{path}: {exc.read().decode('utf-8')}") from exc


def clear_previous_synthetic_records() -> None:
    if not DB_PATH.exists():
        return
    with sqlite3.connect(DB_PATH) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("DELETE FROM sessions WHERE participant_type = 'synthetic'")


def run_persona(persona: dict) -> dict:
    session = request_json(
        "/api/sessions",
        {
            "participant_code": persona["code"],
            "participant_type": "synthetic",
            "consent": True,
            "pre_answers": persona["pre"],
        },
    )
    outcomes = []
    for attempt_no, (image_id, x, y, side, patch_type) in enumerate(persona["actions"], start=1):
        outcomes.append(
            request_json(
                "/api/predict",
                {
                    "session_id": session["session_id"],
                    "image_id": image_id,
                    "attempt_no": attempt_no,
                    "patch_x": x,
                    "patch_y": y,
                    "patch_side_percent": side,
                    "patch_type": patch_type,
                    "elapsed_ms": 25_000 + attempt_no * 18_000,
                },
            )
        )
    feedback = request_json(
        "/api/feedback",
        {
            "session_id": session["session_id"],
            "sus_answers": persona["sus"],
            "post_answers": CORRECT,
            "req_functionality": persona["ratings"][0],
            "req_learnability": persona["ratings"][1],
            "req_interpretability": persona["ratings"][2],
            "req_data_clarity": persona["ratings"][3],
            "comments": persona["comment"],
        },
    )
    return {
        "participant_code": persona["code"],
        "profile": persona["profile"],
        "attempts": len(outcomes),
        "prediction_changes": sum(item["prediction_changed"] for item in outcomes),
        "successful_attacks": sum(item["success"] for item in outcomes),
        **feedback,
    }


def write_findings(summary: dict, results: list[dict]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"status": "synthetic pilot only", "summary": summary, "personas": results}
    (OUTPUT_DIR / "synthetic-pilot-summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    ratings = summary["requirement_ratings"]
    findings = f"""# Synthetic usability pilot findings

> **Evidence status:** This is a scripted, synthetic walkthrough by six defined personas. It tests the prototype and evaluation pipeline. It is not evidence from human participants and must not be presented as such.

## Procedure

- Six synthetic personas completed the pre-test, three or four real model attacks, the post-test, the ten-item SUS, four requirement-specific questions, and an open comment.
- Attack outputs came from the actual MobileNetV3-Small inference endpoint. Attitudes, SUS ratings, comments, and persona behaviours were authored scenarios.
- All records are marked `participant_type = synthetic` in SQLite and can be separated from future real-user records.

## Pipeline results

- Completed synthetic sessions: **{summary['completed_feedback']} of {summary['sessions']}**
- Logged attacks: **{summary['attempts']}**
- Successful attacks under the 10% area limit: **{summary['success_rate']}%**
- Mean patch area: **{summary['mean_patch_area_percent']}%**
- Mean scripted attempt time: **{summary['mean_attempt_time_seconds']} seconds**
- Mean SUS scenario score: **{summary['mean_sus']}/100**
- Mean knowledge gain: **{summary['mean_learning_gain']} points out of 4**

## Requirement signals

| Requirement | Synthetic mean (1-5) | Interpretation for the next iteration |
|---|---:|---|
| Functionality | {ratings['functionality']} | Preserve direct manipulation and verify errors during real moderated sessions. |
| Learnability | {ratings['learnability']} | Keep pre/post measures and ask users to explain position-versus-size effects aloud. |
| Interpretability | {ratings['interpretability']} | Add side-by-side attempt comparison and define Top-1/confidence in context. |
| Data clarity | {ratings['data_clarity']} | Repeat the recording notice near final submission, not only at consent. |

## Design changes indicated by the walkthrough

1. Add a comparison view for two selected attempts, because several personas need evidence beyond a single result.
2. Add keyboard controls or numeric position fields for precise and accessible patch placement.
3. Define Top-1 and confidence close to the result panel, using concise contextual help.
4. Keep SUS for comparability, but monitor questionnaire fatigue in real sessions.
5. Add filters to the session log before larger studies.

## Next evidence needed

Run a small real-user formative study with 5-8 students. Report individual completion, observed problems, quotations with consent, SUS distribution, pre/post differences, and requirement-level evidence separately from this synthetic pilot.
"""
    (OUTPUT_DIR / "synthetic-pilot-findings.md").write_text(findings, encoding="utf-8")


def main() -> None:
    request_json("/api/health")
    clear_previous_synthetic_records()
    results = [run_persona(persona) for persona in PERSONAS]
    summary = request_json("/api/summary?participant_type=synthetic")
    write_findings(summary, results)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
