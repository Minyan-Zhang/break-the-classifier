# Usage Data Dictionary

The v3 database is `data/usage-v3.sqlite3`. It contains no names, email addresses or network identifiers.

## Sessions

`id` is a random UUID. `participant_code` is an anonymous code supplied at start. `record_type` is one of `self_test`, `synthetic` or `approved_participant`. `pre_answers` stores the baseline concept responses as JSON. `app_version` supports traceability.

## Attempts

Each row stores UTC time, image, attempt number, transformation, normalised severity, transformation parameters, optional occluded area, baseline and current Top-1 outputs, baseline-class confidence, confidence change, prediction-flip flags and elapsed session time.

## Feedback

The table stores ten SUS responses and score, post-session concept answers and score, requirement-specific ratings, and three optional text responses. Self-test and synthetic records must not be analysed as participant evidence.

