# Break the Classifier v3

An offline-first educational laboratory for exploring prediction instability in an ImageNet-pretrained MobileNetV3-Small classifier.

## What is implemented

- Eight fixed demonstration images and pinned `IMAGENET1K_V1` model weights.
- Six visible transformations: occlusion, Gaussian blur, rotation, brightness, contrast and deterministic Gaussian noise.
- Original/transformed comparison, Top-3 predictions, baseline-class confidence change and high-confidence-change flag.
- Side-by-side Grad-CAM for the unmodified baseline class, with an explicit non-causality warning.
- Local anonymous self-test sessions, generalised attempt logs, history, CSV export, SUS and requirement-specific questions.
- Separate `self_test`, `synthetic` and `approved_participant` records; participant mode is disabled unless ethics approval is explicitly configured.
- A deterministic 240-trial technical benchmark with CSV, JSON and charts.

## Code structure

The runtime code is split by responsibility:

- `app.py` - FastAPI routes, request validation and experiment workflow.
- `database.py` - SQLite path, connection handling and table creation.
- `classifier.py` - MobileNetV3 loading, prediction and Grad-CAM.
- `image_transforms.py` - the six image transformations and image helpers.
- `static/app.js` - browser state, interface updates and event handlers.
- `tests/test_image_transforms.py` - transformation behaviour.
- `tests/test_scoring.py` - knowledge and SUS scoring.
- `tests/test_api.py` - real local HTTP workflow using Uvicorn.

The source favours named functions, ordinary loops and explicit
`if/elif/else` branches. Start with `app.py`, then follow its imports into
the smaller modules.

## Run in VS Code on Windows

Open this folder in VS Code, then run in its PowerShell terminal:

```powershell
python -m uvicorn app:app --host 127.0.0.1 --port 8770
```

Open `http://127.0.0.1:8770`. You can also double-click `start-windows.cmd`.

If dependencies are not installed:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8770
```

If PowerShell blocks `Activate.ps1`, use `.venv\Scripts\python.exe` directly as shown above. Activation is optional.

### Proxy error during installation

`ProxyError`, repeated retries, or Windows error 10061 means `pip` is trying to use an unavailable proxy. Inspect and clear only stale proxy settings:

```powershell
python -m pip config list
Get-ChildItem Env: | Where-Object Name -match 'proxy'
$env:HTTP_PROXY=""
$env:HTTPS_PROXY=""
python -m pip install -r requirements.txt
```

On a managed university network, use the proxy details supplied by IT instead of clearing a required proxy. The first model run also needs the approximately 10 MB torchvision weights unless they are already cached.

## Reproduce the evaluation

```powershell
python -m unittest discover -s tests -v
python scripts\run_benchmark.py
```

Benchmark outputs are written to `evaluation/technical-benchmark/`. The benchmark compares each transformed prediction with its own unmodified baseline; it does not calculate ground-truth accuracy.
If the benchmark reports that `matplotlib` is missing, install the complete
`requirements.txt` in the same Python environment before running it again.

## Data and ethics

The default database is `data/usage-v3.sqlite3`. Set `BTC_DB_PATH` to use a different location. Genuine participant mode additionally requires `BTC_ETHICS_APPROVED=1`, which must only be set after the required School procedure has been completed. Synthetic and self-test records are development evidence, not participant evidence.
