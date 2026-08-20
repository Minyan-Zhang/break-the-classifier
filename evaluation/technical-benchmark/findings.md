# Technical Benchmark Findings

## Design

The benchmark used one pinned MobileNetV3-Small ImageNet-1K V1 model, eight fixed `skimage.data` demonstration images, six transformations and five normalised severity levels. This gives 240 trials. Occlusion used a centred black patch; noise used seed 5086. A prediction flip means that transformed Top-1 differs from the image's unmodified Top-1. Because no audited ground-truth dataset is used, flip rate is not accuracy or error rate.

## Main results

Blur produced the highest overall flip rate (60.0%) and largest mean loss in baseline-class confidence (26.93 percentage points). At maximum blur, all eight images changed Top-1 prediction. Occlusion and noise each produced a 40.0% overall flip rate, followed by rotation (37.5%), contrast (27.5%) and brightness (20.0%).

Severity was informative but not uniformly monotonic. Occlusion flip rate rose from 12.5% at severity 0.2 to 62.5% at 1.0; rotation rose from 12.5% to 75.0%; blur rose from 37.5% to 100.0%. Contrast fell from 37.5% at 0.6 to 25.0% at 0.8 before reaching 50.0% at 1.0. Some mean confidence changes were negative, meaning the baseline class became more confident under a mild transformation. These observations support displaying complete trajectories rather than assuming a linear confidence response.

Image effects were substantial. Across each image's 30 transformed trials, the clock image changed prediction in 25 trials while the camera changed in only one. This range cautions against ranking transformations without reporting image composition and baseline behaviour.

High-confidence changed predictions were uncommon under the selected 70% threshold: 5.0% of occlusion and rotation trials, 2.5% of blur trials, and none for brightness, contrast or noise. The existence of such trials nevertheless demonstrates why confidence should not be presented as correctness.

## Interpretation limits

The image set is deliberately small and heterogeneous, baseline labels are not all semantically correct, severity scales are normalised rather than perceptually equated, and only one model is evaluated. The results establish demonstrable behaviours in the artefact and answer the scoped project questions; they do not estimate population-level ImageNet robustness.

