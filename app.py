from __future__ import annotations

import csv
import io
import json
import os
import sqlite3
import time
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image
from pydantic import BaseModel, Field

from classifier import MODEL_NAME, create_gradcam, model_is_loaded, predict
from database import DB_PATH, db_connection, init_database, utc_now
from image_transforms import TRANSFORMS, apply_transform, image_data_url


ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
IMAGE_DIR = STATIC_DIR / "images"

CHALLENGES = {
    "cat": ("Cat", "chelsea.png", "Compare face, body and background evidence."),
    "coffee": ("Coffee", "coffee.png", "Test cup shape, liquid and surrounding context."),
    "rocket": ("Rocket", "rocket.jpg", "Probe sensitivity to structure and sky context."),
    "astronaut": ("Astronaut", "astronaut.png", "Compare the person with the surrounding scene."),
    "camera": ("Camera", "camera.png", "Test a monochrome object with strong geometry."),
    "clock": ("Clock", "clock_motion.png", "Explore motion blur and radial structure."),
    "horse": ("Horse silhouette", "horse.png", "Test a shape-dominant, texture-light image."),
    "motorcycle": ("Motorcycle", "motorcycle_left.png", "Explore fine structure and background dependence."),
}

CORRECT_KNOWLEDGE = {
    "confidence": "not_guarantee",
    "severity": "can_be_nonlinear",
    "explanation": "model_evidence_not_causality",
    "robustness": "varies_by_image_and_transform",
}

def score_knowledge(answers: dict[str, str]) -> int:
    score = 0
    for question, correct_answer in CORRECT_KNOWLEDGE.items():
        if answers.get(question) == correct_answer:
            score += 1
    return score


def score_sus(answers: list[int]) -> float:
    if len(answers) != 10:
        raise ValueError("SUS requires ten answers from 1 to 5")

    total = 0
    for index, value in enumerate(answers):
        if value < 1 or value > 5:
            raise ValueError("SUS requires ten answers from 1 to 5")
        if index % 2 == 0:
            total += value - 1
        else:
            total += 5 - value
    return total * 2.5


@lru_cache(maxsize=len(CHALLENGES))
def load_image(image_id: str) -> Image.Image:
    if image_id not in CHALLENGES:
        raise ValueError("Unknown image")
    return Image.open(IMAGE_DIR / CHALLENGES[image_id][1]).convert("RGB")


@lru_cache(maxsize=len(CHALLENGES))
def baseline(image_id: str) -> dict:
    top, probabilities = predict(load_image(image_id))
    return {"top": top, "probabilities": probabilities.tolist()}


class SessionRequest(BaseModel):
    participant_code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_-]+$")
    record_type: Literal["self_test", "synthetic", "approved_participant"] = "self_test"
    local_storage_ack: bool
    pre_answers: dict[str, str] = Field(default_factory=dict)


class PredictionRequest(BaseModel):
    session_id: str
    image_id: str
    transform_type: str
    severity: float = Field(ge=0, le=1)
    parameters: dict = Field(default_factory=dict)
    attempt_no: int = Field(ge=1, le=10000)
    elapsed_ms: int = Field(ge=0, le=86_400_000)


class ExplainRequest(BaseModel):
    image_id: str
    transform_type: str
    severity: float = Field(ge=0, le=1)
    parameters: dict = Field(default_factory=dict)


class FeedbackRequest(BaseModel):
    session_id: str
    sus_answers: list[int]
    post_answers: dict[str, str]
    requirement_answers: dict[str, int]
    most_useful: str = Field(default="", max_length=2000)
    confusing: str = Field(default="", max_length=2000)
    suggestion: str = Field(default="", max_length=2000)


app = FastAPI(title="Break the Classifier", version="3.0.0")


@app.on_event("startup")
def startup() -> None:
    init_database()


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "version": app.version,
        "model": MODEL_NAME,
        "model_loaded": model_is_loaded(),
        "database": DB_PATH.name,
    }


@app.get("/api/challenges")
def challenges() -> dict:
    items = []
    for image_id, (title, filename, prompt) in CHALLENGES.items():
        base = baseline(image_id)
        items.append(
            {
                "id": image_id,
                "title": title,
                "image_url": f"/images/{filename}",
                "prompt": prompt,
                "baseline": base["top"],
            }
        )
    return {"challenges": items, "transforms": TRANSFORMS, "model": MODEL_NAME}


@app.post("/api/sessions", status_code=201)
def create_session(request: SessionRequest) -> dict:
    if not request.local_storage_ack:
        raise HTTPException(400, "Local-storage acknowledgement is required")
    if request.record_type == "approved_participant" and os.environ.get("BTC_ETHICS_APPROVED") != "1":
        raise HTTPException(403, "Participant mode is disabled until BTC_ETHICS_APPROVED=1 is set after approval")
    session_id = str(uuid.uuid4())
    pre_score = score_knowledge(request.pre_answers)
    with db_connection() as db:
        db.execute(
            "INSERT INTO sessions VALUES (?, ?, ?, ?, ?, NULL, ?, ?, ?)",
            (session_id, request.participant_code, request.record_type, int(request.local_storage_ack), utc_now(), json.dumps(request.pre_answers), pre_score, app.version),
        )
    return {"session_id": session_id, "pre_score": pre_score, "record_type": request.record_type}


def require_session(session_id: str) -> sqlite3.Row:
    with db_connection() as db:
        row = db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Session not found")
    return row


@app.post("/api/predict")
def prediction(request: PredictionRequest) -> dict:
    require_session(request.session_id)
    if request.image_id not in CHALLENGES:
        raise HTTPException(400, "Unknown image")
    if request.transform_type not in TRANSFORMS:
        raise HTTPException(400, "Unknown transformation")
    start = time.perf_counter()
    original = load_image(request.image_id)
    transformed = apply_transform(original, request.transform_type, request.severity, request.parameters)
    base = baseline(request.image_id)
    top, probabilities = predict(transformed.image)
    baseline_index = base["top"][0]["index"]
    baseline_class_confidence = float(probabilities[baseline_index]) * 100
    confidence_drop = base["top"][0]["confidence"] - baseline_class_confidence
    changed = top[0]["index"] != baseline_index
    high_confidence_change = changed and top[0]["confidence"] >= 70
    inference_ms = round((time.perf_counter() - start) * 1000)

    with db_connection() as db:
        cursor = db.execute(
            """INSERT INTO attempts (
                session_id, created_at, image_id, attempt_no, transform_type, severity,
                parameters_json, affected_area_percent, original_label, original_confidence,
                current_label, current_confidence, baseline_class_confidence,
                confidence_drop_pp, prediction_changed, high_confidence_change, elapsed_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                request.session_id, utc_now(), request.image_id, request.attempt_no,
                request.transform_type, request.severity, json.dumps(transformed.parameters),
                transformed.affected_area_percent, base["top"][0]["label"], base["top"][0]["confidence"],
                top[0]["label"], top[0]["confidence"], round(baseline_class_confidence, 2),
                round(confidence_drop, 2), int(changed), int(high_confidence_change), request.elapsed_ms,
            ),
        )
        attempt_id = cursor.lastrowid

    return {
        "attempt_id": attempt_id,
        "original": base["top"],
        "current": top,
        "baseline_class_confidence": round(baseline_class_confidence, 2),
        "confidence_drop_pp": round(confidence_drop, 2),
        "prediction_changed": changed,
        "high_confidence_change": high_confidence_change,
        "severity": request.severity,
        "parameters": transformed.parameters,
        "affected_area_percent": transformed.affected_area_percent,
        "transformed_image": image_data_url(transformed.image),
        "inference_ms": inference_ms,
    }


@app.post("/api/explain")
def explain(request: ExplainRequest) -> dict:
    if request.image_id not in CHALLENGES:
        raise HTTPException(400, "Unknown image")
    if request.transform_type not in TRANSFORMS:
        raise HTTPException(400, "Unknown transformation")
    original = load_image(request.image_id)
    transformed = apply_transform(original, request.transform_type, request.severity, request.parameters)
    base = baseline(request.image_id)
    target_index = base["top"][0]["index"]
    original_cam = create_gradcam(original, target_index)
    transformed_cam = create_gradcam(transformed.image, target_index)
    return {
        "target_label": base["top"][0]["label"],
        "original_cam": image_data_url(original_cam),
        "transformed_cam": image_data_url(transformed_cam),
        "note": "Grad-CAM highlights model evidence for the baseline class; it is not a causal proof.",
    }


@app.get("/api/history/{session_id}")
def history(session_id: str) -> dict:
    require_session(session_id)
    with db_connection() as db:
        rows = db.execute("SELECT * FROM attempts WHERE session_id = ? ORDER BY id", (session_id,)).fetchall()
    attempts = []
    for row in rows:
        item = dict(row)
        item["parameters"] = json.loads(item.pop("parameters_json"))
        attempts.append(item)
    return {"attempts": attempts}


@app.post("/api/feedback")
def feedback(request: FeedbackRequest) -> dict:
    require_session(request.session_id)
    try:
        sus = score_sus(request.sus_answers)
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    post_score = score_knowledge(request.post_answers)
    with db_connection() as db:
        db.execute(
            """INSERT OR REPLACE INTO feedback VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                request.session_id, utc_now(), json.dumps(request.sus_answers), sus,
                json.dumps(request.post_answers), post_score, json.dumps(request.requirement_answers),
                request.most_useful, request.confusing, request.suggestion,
            ),
        )
        db.execute("UPDATE sessions SET completed_at = ? WHERE id = ?", (utc_now(), request.session_id))
        pre_score = db.execute("SELECT pre_score FROM sessions WHERE id = ?", (request.session_id,)).fetchone()[0]
    return {"sus_score": sus, "pre_score": pre_score, "post_score": post_score, "knowledge_change": post_score - pre_score}


@app.get("/api/summary")
def summary(record_type: str = Query(default="self_test")) -> dict:
    if record_type not in {"self_test", "synthetic", "approved_participant"}:
        raise HTTPException(400, "Invalid record type")
    with db_connection() as db:
        counts = db.execute(
            """SELECT COUNT(DISTINCT s.id) sessions, COUNT(a.id) attempts,
               COALESCE(AVG(a.prediction_changed) * 100, 0) flip_rate,
               COALESCE(AVG(a.confidence_drop_pp), 0) mean_confidence_drop
               FROM sessions s LEFT JOIN attempts a ON a.session_id=s.id WHERE s.record_type=?""",
            (record_type,),
        ).fetchone()
        transform_rows = db.execute(
            """SELECT a.transform_type, COUNT(*) attempts, AVG(a.prediction_changed)*100 flip_rate,
               AVG(a.confidence_drop_pp) mean_confidence_drop
               FROM attempts a JOIN sessions s ON s.id=a.session_id
               WHERE s.record_type=? GROUP BY a.transform_type ORDER BY a.transform_type""",
            (record_type,),
        ).fetchall()
        by_transform = []
        for row in transform_rows:
            by_transform.append(dict(row))
    return {"record_type": record_type, "totals": dict(counts), "by_transform": by_transform}


@app.get("/api/export/{table}")
def export(
    table: Literal["sessions", "attempts", "feedback"],
    record_type: str = Query(default="self_test"),
    session_id: str | None = Query(default=None),
):
    if table == "sessions":
        query = "SELECT s.* FROM sessions s WHERE s.record_type=?"
    elif table == "attempts":
        query = (
            "SELECT t.* FROM attempts t JOIN sessions s ON s.id=t.session_id "
            "WHERE s.record_type=?"
        )
    else:
        query = (
            "SELECT t.* FROM feedback t JOIN sessions s ON s.id=t.session_id "
            "WHERE s.record_type=?"
        )

    arguments: list[str] = [record_type]
    if session_id:
        query += " AND s.id=?"
        arguments.append(session_id)
    with db_connection() as db:
        rows = db.execute(query, arguments).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    if rows:
        writer.writerow(rows[0].keys())
        writer.writerows([tuple(row) for row in rows])
    response = StreamingResponse(iter([output.getvalue()]), media_type="text/csv")
    response.headers["Content-Disposition"] = f'attachment; filename="{table}-{record_type}.csv"'
    return response


@app.delete("/api/sessions/{session_id}", status_code=204)
def delete_session(session_id: str) -> None:
    require_session(session_id)
    with db_connection() as db:
        db.execute("DELETE FROM sessions WHERE id=?", (session_id,))


@app.exception_handler(ValueError)
def value_error_handler(_request, error: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(error)})


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
