# Requirements and Evaluation Question Matrix

This matrix ensures that each requirement is evaluated with evidence that fits that requirement. SUS is used as a broad usability benchmark; it does not replace requirement-specific questions or behavioural data.

| ID | Requirement | Behavioural evidence | Evaluation question | Measure and provisional criterion |
|---|---|---|---|---|
| R1 | The system shall let a student place an occlusion, run real inference, and receive a result. | Task completion, API errors, attempts recorded | “The controls reliably let me place an occlusion and receive a result.” | Completion without facilitator intervention; rating >= 4/5; no blocking error |
| R2 | The interaction shall be learnable and efficient for students. | Time to first valid result, attempts, observed help requests | SUS items 3, 4, 7 and 10; “The challenge helped me understand how position and size affect a classifier.” | Median first-result time <= 2 minutes; SUS reported descriptively; requirement rating >= 4/5 |
| R3 | The activity shall improve understanding of occlusion attacks. | Four-item pre/post knowledge score and participant explanation | Four concept-matched questions on confidence, position/size, attack possibility, and class-defining features | Positive median learning gain; at least 75% correct post-test answers |
| R4 | Results shall make model behaviour interpretable without overstating causality. | Ability to compare original/current labels, confidence drop and Top-3 | “The prediction, confidence drop and reflection made the attack outcome understandable.” | Rating >= 4/5; participant can explain one result in their own words |
| R5 | Data collection shall be transparent and privacy-conscious. | Consent completion, anonymous code, successful local export | “I understood what usage data was recorded and how it would be used.” | 100% consent before logging; rating >= 4/5; no direct identifiers collected |
| R6 | The challenge rule shall be clear and meaningful. | Whether participants can state the “Top-1 change under 10% area” goal | Moderated prompt: “What counts as a successful attack in this activity?” | At least 80% state both prediction change and area limit correctly |

## Four Knowledge Concepts

The pre-test and post-test use different wording but retain the same answer keys. This reduces simple recall of wording while allowing a direct score comparison.

1. A confidence score is not a guarantee of correctness.
2. Occlusion outcome depends on both patch position and patch size.
3. An image can remain recognisable to a person while the classifier changes its prediction.
4. Class-defining object features are a reasoned starting point for testing model reliance.

## Data Sources

- `sessions`: participant type, consent, timestamps, pre-test answers and score.
- `attempts`: image, patch type/position/area, predictions, confidence drop, success and elapsed time.
- `feedback`: SUS answers/score, post-test/learning gain, four requirement ratings and comments.
- CSV exports: auditable copies of all three tables, with real and synthetic records distinguishable.

## Analysis Rule

Synthetic pilot records validate the workflow only. Acceptance decisions must be based on future real-user data, reported separately and with the study limitations stated.
