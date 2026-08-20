# Requirements and Evaluation Questions

| ID | Requirement | Evaluation question | Measure / evidence | Acceptance criterion |
|---|---|---|---|---|
| R1 | Compare original and transformed inputs | Can a user inspect both states without changing screens? | Browser inspection at desktop and mobile widths | Both images visible, labelled and non-overlapping |
| R2 | Support human-interpretable attacks | Are occlusion, blur, rotation, brightness, contrast and noise available with explicit severity? | Feature and API test | Six transformations; severity constrained to 0-1 |
| R3 | Separate confidence from correctness | Does the result distinguish baseline stability, confidence and ground truth? | Content inspection; requirement question R3 | No changed prediction described automatically as an error |
| R4 | Provide model explanation | Can the user compare baseline-class Grad-CAM for both inputs? | Endpoint test and browser inspection | Two labelled heatmaps plus limitation note |
| R5 | Record usage traceably | Is every attempt stored with transformation, parameters, outcomes and elapsed time? | SQLite/API integration test and CSV export | Required fields present; session history updates after every attempt |
| R6 | Reproduce the technical study | Can the fixed benchmark be recreated from source? | `scripts/run_benchmark.py`, pinned weights, fixed seeds | 240 trials and identical discrete outcomes on the supported stack |
| R7 | Protect research integrity | Are synthetic, self-test and approved-participant records distinguishable? | Database constraint and participant-mode guard | Participant mode disabled unless explicit approval flag set |
| R8 | Support keyboard/mobile access | Are controls operable and content non-overlapping at 390 and 1440 px? | Browser QA and automated accessibility checks | No critical browser-console or layout failures |

The in-system 1-5 requirement questions are development instruments, not evidence of learning effectiveness unless the approved participant procedure is used.

