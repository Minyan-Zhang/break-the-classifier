from __future__ import annotations

import base64
import io
import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter


TRANSFORMS = {
    "occlusion": {
        "name": "Occlusion",
        "description": "Cover a movable square region and test reliance on local evidence.",
        "severity_label": "Patch size",
    },
    "blur": {
        "name": "Gaussian blur",
        "description": "Remove fine texture while preserving coarse shape and colour.",
        "severity_label": "Blur radius",
    },
    "rotation": {
        "name": "Rotation",
        "description": "Rotate the scene to test sensitivity to orientation.",
        "severity_label": "Angle",
    },
    "brightness": {
        "name": "Brightness",
        "description": "Darken the image while retaining its spatial structure.",
        "severity_label": "Darkening",
    },
    "contrast": {
        "name": "Contrast",
        "description": "Compress differences between light and dark regions.",
        "severity_label": "Contrast loss",
    },
    "noise": {
        "name": "Gaussian noise",
        "description": "Add deterministic pixel noise that disrupts local texture.",
        "severity_label": "Noise level",
    },
}


@dataclass(frozen=True)
class TransformResult:
    image: Image.Image
    parameters: dict[str, float | str | int]
    affected_area_percent: float | None


def clamp(value: float, low: float, high: float) -> float:
    if value < low:
        return low
    if value > high:
        return high
    return value


def severity_value(transform_type: str, severity: float) -> str:
    severity = clamp(severity, 0.0, 1.0)
    if transform_type == "occlusion":
        side = 8 + severity * 30
        return f"{side:.1f}% side ({side * side / 100:.1f}% area)"
    elif transform_type == "blur":
        return f"{0.2 + severity * 8:.1f}px radius"
    elif transform_type == "rotation":
        return f"{severity * 35:.1f} degrees"
    elif transform_type == "brightness":
        return f"{severity * 75:.0f}% darker"
    elif transform_type == "contrast":
        return f"{severity * 90:.0f}% lower"
    elif transform_type == "noise":
        return f"sigma {severity * 0.22:.3f}"
    else:
        raise ValueError(f"Unknown transform: {transform_type}")


def apply_occlusion(image: Image.Image, severity: float, parameters: dict) -> TransformResult:
    side_fraction = 0.08 + severity * 0.30
    x = clamp(float(parameters.get("x", 0.5)), 0.0, 1.0)
    y = clamp(float(parameters.get("y", 0.5)), 0.0, 1.0)
    patch_type = str(parameters.get("patch_type", "black"))
    if patch_type not in {"black", "grey", "blur"}:
        patch_type = "black"

    side = max(1, round(min(image.size) * side_fraction))
    left = round(x * image.width - side / 2)
    top = round(y * image.height - side / 2)
    left = int(clamp(left, 0, image.width - side))
    top = int(clamp(top, 0, image.height - side))
    box = (left, top, left + side, top + side)

    result = image.copy()
    if patch_type == "blur":
        radius = max(3, side / 5)
        patch = result.crop(box).filter(ImageFilter.GaussianBlur(radius=radius))
    elif patch_type == "grey":
        patch = Image.new("RGB", (side, side), (128, 128, 128))
    else:
        patch = Image.new("RGB", (side, side), (0, 0, 0))
    result.paste(patch, box)

    area = (side * side) / (image.width * image.height) * 100
    used_parameters = {
        "x": round(x, 4),
        "y": round(y, 4),
        "patch_type": patch_type,
        "side_percent": round(side_fraction * 100, 2),
    }
    return TransformResult(result, used_parameters, round(area, 3))


def apply_blur(image: Image.Image, severity: float) -> TransformResult:
    radius = 0.2 + severity * 8
    result = image.filter(ImageFilter.GaussianBlur(radius=radius))
    return TransformResult(result, {"radius_px": round(radius, 3)}, None)


def apply_rotation(image: Image.Image, severity: float) -> TransformResult:
    degrees = severity * 35
    result = image.rotate(
        degrees,
        resample=Image.Resampling.BILINEAR,
        expand=False,
        fillcolor=(127, 127, 127),
    )
    return TransformResult(result, {"degrees": round(degrees, 3)}, None)


def apply_brightness(image: Image.Image, severity: float) -> TransformResult:
    factor = 1 - severity * 0.75
    result = ImageEnhance.Brightness(image).enhance(factor)
    return TransformResult(result, {"factor": round(factor, 3)}, None)


def apply_contrast(image: Image.Image, severity: float) -> TransformResult:
    factor = 1 - severity * 0.9
    result = ImageEnhance.Contrast(image).enhance(factor)
    return TransformResult(result, {"factor": round(factor, 3)}, None)


def apply_noise(image: Image.Image, severity: float, seed: int) -> TransformResult:
    sigma = severity * 0.22
    pixels = np.asarray(image, dtype=np.float32) / 255.0
    generator = np.random.default_rng(seed)
    noise = generator.normal(0.0, sigma, pixels.shape)
    noisy_pixels = np.clip(pixels + noise, 0.0, 1.0)
    result = Image.fromarray((noisy_pixels * 255).astype(np.uint8), "RGB")
    return TransformResult(result, {"sigma": round(sigma, 4), "seed": seed}, None)


def apply_transform(
    image: Image.Image,
    transform_type: str,
    severity: float,
    parameters: dict | None = None,
    seed: int = 5086,
) -> TransformResult:
    severity = clamp(float(severity), 0.0, 1.0)
    if parameters is None:
        parameters = {}
    source = image.convert("RGB")

    if transform_type == "occlusion":
        return apply_occlusion(source, severity, parameters)
    elif transform_type == "blur":
        return apply_blur(source, severity)
    elif transform_type == "rotation":
        return apply_rotation(source, severity)
    elif transform_type == "brightness":
        return apply_brightness(source, severity)
    elif transform_type == "contrast":
        return apply_contrast(source, severity)
    elif transform_type == "noise":
        return apply_noise(source, severity, seed)
    else:
        raise ValueError(f"Unknown transform: {transform_type}")


def image_data_url(image: Image.Image, quality: int = 88) -> str:
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, format="JPEG", quality=quality, optimize=True)
    payload = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{payload}"


def colourise_cam(cam: np.ndarray) -> np.ndarray:
    cam = np.clip(cam, 0.0, 1.0)
    red = np.clip(1.5 - np.abs(4 * cam - 3), 0, 1)
    green = np.clip(1.5 - np.abs(4 * cam - 2), 0, 1)
    blue = np.clip(1.5 - np.abs(4 * cam - 1), 0, 1)
    return np.stack([red, green, blue], axis=-1)


def overlay_cam(image: Image.Image, cam: np.ndarray, alpha: float = 0.42) -> Image.Image:
    heat = Image.fromarray((colourise_cam(cam) * 255).astype(np.uint8), "RGB").resize(image.size, Image.Resampling.BILINEAR)
    return Image.blend(image.convert("RGB"), heat, alpha)


def safe_mean(values: list[float]) -> float:
    if not values:
        return math.nan
    return sum(values) / len(values)
