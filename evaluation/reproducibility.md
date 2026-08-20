# Reproducibility Statement

## Fixed components

- Model: `torchvision.models.mobilenet_v3_small`.
- Weights: `MobileNet_V3_Small_Weights.IMAGENET1K_V1`, not the mutable `DEFAULT` alias.
- Preprocessing: the transform bundled with those weights (resize, centre crop and normalisation).
- Images: eight named files under `static/images/`.
- Transform levels: 0.2, 0.4, 0.6, 0.8 and 1.0.
- Occlusion benchmark position/material: centre, black.
- Gaussian-noise seed: 5086.
- Decision metrics: transformed Top-1 disagreement with clean Top-1; clean-class confidence difference; changed Top-1 confidence at least 70%.

## Commands

```powershell
python -m unittest discover -s tests -v
python scripts\run_benchmark.py
```

The benchmark creates `benchmark-trials.csv`, `benchmark-summary.csv`, `benchmark-summary.json` and three PNG charts. Discrete labels and flip flags should reproduce on the documented package versions and weight file. Small floating-point differences can occur across PyTorch builds and hardware.

On the tested Windows Anaconda stack, importing Torch and Matplotlib can load duplicate Intel OpenMP runtimes. The benchmark sets `KMP_DUPLICATE_LIB_OK=TRUE` locally to permit plotting. This is an environment workaround and does not alter model inputs, outputs or metric calculations.

