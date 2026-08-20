from __future__ import annotations

import threading

import torch
from PIL import Image
from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

from image_transforms import overlay_cam


WEIGHTS = MobileNet_V3_Small_Weights.IMAGENET1K_V1
MODEL_NAME = "MobileNetV3-Small / ImageNet-1K V1"

_model = None
_model_lock = threading.RLock()


def model_is_loaded() -> bool:
    return _model is not None


def get_model():
    global _model

    if _model is not None:
        return _model

    with _model_lock:
        if _model is None:
            _model = mobilenet_v3_small(weights=WEIGHTS)
            _model.eval()
    return _model


def predict_without_lock(image: Image.Image) -> tuple[list[dict], torch.Tensor]:
    model = get_model()
    tensor = WEIGHTS.transforms()(image).unsqueeze(0)

    with torch.inference_mode():
        logits = model(tensor)
        probabilities = logits.softmax(dim=1)[0]

    values, indices = probabilities.topk(3)
    top_three = []
    for value, index in zip(values, indices):
        class_index = int(index)
        item = {
            "index": class_index,
            "label": WEIGHTS.meta["categories"][class_index],
            "confidence": round(float(value) * 100, 2),
        }
        top_three.append(item)
    return top_three, probabilities


def predict(image: Image.Image) -> tuple[list[dict], torch.Tensor]:
    with _model_lock:
        return predict_without_lock(image)


def create_gradcam(image: Image.Image, target_index: int) -> Image.Image:
    with _model_lock:
        activations: list[torch.Tensor] = []
        gradients: list[torch.Tensor] = []
        model = get_model()
        layer = model.features[-1]

        def save_activations(_module, _inputs, output):
            activations.append(output.detach())

        def save_gradients(_module, _grad_input, grad_output):
            gradients.append(grad_output[0].detach())

        forward_handle = layer.register_forward_hook(save_activations)
        backward_handle = layer.register_full_backward_hook(save_gradients)

        try:
            tensor = WEIGHTS.transforms()(image).unsqueeze(0)
            model.zero_grad(set_to_none=True)
            logits = model(tensor)
            logits[0, target_index].backward()

            channel_weights = gradients[-1].mean(dim=(2, 3), keepdim=True)
            cam = (channel_weights * activations[-1]).sum(dim=1)[0]
            cam = torch.relu(cam)

            maximum = float(cam.max())
            if maximum > 0:
                cam = cam / maximum

            return overlay_cam(image, cam.cpu().numpy())
        finally:
            forward_handle.remove()
            backward_handle.remove()
