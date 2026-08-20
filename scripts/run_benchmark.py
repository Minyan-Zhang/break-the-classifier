from __future__ import annotations

import csv
import json
import os
import shutil
import sys
from collections import defaultdict
from pathlib import Path

# Some Anaconda Windows builds bundle a second Intel OpenMP runtime through
# Matplotlib. This keeps the offline benchmark runnable on that supported stack.
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import CHALLENGES, TRANSFORMS, baseline, load_image, predict  # noqa: E402
from image_transforms import apply_transform, safe_mean, severity_value  # noqa: E402


OUTPUT = ROOT / "evaluation" / "technical-benchmark"
SEVERITIES = [0.2, 0.4, 0.6, 0.8, 1.0]
COLOURS = {
    "occlusion": "#1769aa", "blur": "#147d74", "rotation": "#b24c16",
    "brightness": "#7a5195", "contrast": "#8b6d1f", "noise": "#a83232",
}


def run() -> tuple[list[dict], list[dict]]:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    for image_id in CHALLENGES:
        original = load_image(image_id)
        base = baseline(image_id)
        baseline_index = base["top"][0]["index"]
        for transform_type in TRANSFORMS:
            for severity_index, severity in enumerate(SEVERITIES, start=1):
                params = {"x": 0.5, "y": 0.5, "patch_type": "black"} if transform_type == "occlusion" else {}
                transformed = apply_transform(original, transform_type, severity, params, seed=5086)
                top, probabilities = predict(transformed.image)
                baseline_class_confidence = float(probabilities[baseline_index]) * 100
                changed = top[0]["index"] != baseline_index
                rows.append({
                    "image_id": image_id,
                    "baseline_label": base["top"][0]["label"],
                    "baseline_confidence": base["top"][0]["confidence"],
                    "transform_type": transform_type,
                    "severity_index": severity_index,
                    "severity": severity,
                    "severity_value": severity_value(transform_type, severity),
                    "parameters": json.dumps(transformed.parameters, sort_keys=True),
                    "current_label": top[0]["label"],
                    "current_confidence": top[0]["confidence"],
                    "baseline_class_confidence": round(baseline_class_confidence, 4),
                    "confidence_drop_pp": round(base["top"][0]["confidence"] - baseline_class_confidence, 4),
                    "prediction_changed": int(changed),
                    "high_confidence_change": int(changed and top[0]["confidence"] >= 70),
                })

    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[row["transform_type"]].append(row)

    summaries = []
    for transform_type, items in grouped.items():
        flipped_images = defaultdict(list)
        for item in items:
            if item["prediction_changed"]:
                flipped_images[item["image_id"]].append(item["severity"])
        minima = [min(values) for values in flipped_images.values()]
        summaries.append({
            "transform_type": transform_type,
            "trials": len(items),
            "flip_rate_percent": round(safe_mean([item["prediction_changed"] for item in items]) * 100, 2),
            "mean_confidence_drop_pp": round(safe_mean([item["confidence_drop_pp"] for item in items]), 2),
            "high_confidence_change_rate_percent": round(safe_mean([item["high_confidence_change"] for item in items]) * 100, 2),
            "images_flipped": len(flipped_images),
            "median_minimum_flip_severity": round(float(np.median(minima)), 2) if minima else None,
        })

    write_csv(OUTPUT / "benchmark-trials.csv", rows)
    write_csv(OUTPUT / "benchmark-summary.csv", summaries)
    (OUTPUT / "benchmark-summary.json").write_text(json.dumps({"trials": len(rows), "images": len(CHALLENGES), "severities": SEVERITIES, "summary": summaries}, indent=2), encoding="utf-8")
    (ROOT / "static" / "benchmark-summary.json").write_text(json.dumps({"trials": len(rows), "summary": summaries}, indent=2), encoding="utf-8")
    make_charts(rows, summaries)
    return rows, summaries


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def aggregate(rows: list[dict], metric: str, transform_type: str, severity: float) -> float:
    values = [float(row[metric]) for row in rows if row["transform_type"] == transform_type and row["severity"] == severity]
    return safe_mean(values)


def make_charts(rows: list[dict], summaries: list[dict]) -> None:
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axis = plt.subplots(figsize=(8.2, 4.7))
    for transform in TRANSFORMS:
        values = [aggregate(rows, "prediction_changed", transform, severity) * 100 for severity in SEVERITIES]
        axis.plot([int(s * 100) for s in SEVERITIES], values, marker="o", linewidth=2, label=TRANSFORMS[transform]["name"], color=COLOURS[transform])
    axis.set(xlabel="Normalised severity (%)", ylabel="Prediction flip rate (%)", ylim=(-3, 103))
    axis.grid(axis="y", alpha=.25); axis.legend(ncol=3, frameon=False, loc="upper left")
    fig.tight_layout(); fig.savefig(OUTPUT / "flip-rate-by-severity.png", dpi=220); plt.close(fig)

    fig, axis = plt.subplots(figsize=(8.2, 4.7))
    for transform in TRANSFORMS:
        values = [aggregate(rows, "confidence_drop_pp", transform, severity) for severity in SEVERITIES]
        axis.plot([int(s * 100) for s in SEVERITIES], values, marker="s", linewidth=2, label=TRANSFORMS[transform]["name"], color=COLOURS[transform])
    axis.axhline(0, color="#444", linewidth=.8)
    axis.set(xlabel="Normalised severity (%)", ylabel="Mean baseline-class confidence drop (pp)")
    axis.grid(axis="y", alpha=.25); axis.legend(ncol=3, frameon=False, loc="upper left")
    fig.tight_layout(); fig.savefig(OUTPUT / "confidence-drop-by-severity.png", dpi=220); plt.close(fig)

    ordered = sorted(summaries, key=lambda item: item["flip_rate_percent"], reverse=True)
    labels = [TRANSFORMS[item["transform_type"]]["name"] for item in ordered]
    fig, axis = plt.subplots(figsize=(8.2, 4.4))
    bars = axis.barh(labels, [item["flip_rate_percent"] for item in ordered], color=[COLOURS[item["transform_type"]] for item in ordered])
    axis.invert_yaxis(); axis.set(xlabel="Prediction flip rate across 40 trials (%)", xlim=(0, 100))
    axis.bar_label(bars, fmt="%.1f%%", padding=4); axis.grid(axis="x", alpha=.25)
    fig.tight_layout(); fig.savefig(OUTPUT / "overall-flip-rate.png", dpi=220); plt.close(fig)

    public = ROOT / "static" / "benchmark"
    public.mkdir(parents=True, exist_ok=True)
    for filename in ("flip-rate-by-severity.png", "confidence-drop-by-severity.png", "overall-flip-rate.png"):
        shutil.copy2(OUTPUT / filename, public / filename)


if __name__ == "__main__":
    trials, summary = run()
    print(f"Wrote {len(trials)} deterministic trials to {OUTPUT}")
    for item in summary:
        print(item)
