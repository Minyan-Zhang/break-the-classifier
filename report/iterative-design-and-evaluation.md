# Iterative Design and Evaluation of Break the Classifier

**Iteration 2 implementation and formative evaluation plan**  
Prepared for supervisor discussion | 2 August 2026

## Executive summary

The second iteration turns the initial low-fidelity occlusion game into a near-complete research prototype for students. The system now runs a pretrained MobileNetV3-Small model locally, supports four image challenges and three occlusion types, records anonymous interactions in SQLite, and evaluates learning, usability, interpretability and data transparency through separate measures. A scripted six-persona walkthrough was used to test the pipeline before involving students. It is explicitly synthetic and is not presented as human-subject evidence.

## 1. Iteration context and objectives

The project follows an iterative software-design cycle: identify an adversarial attack and target dataset, derive requirements, implement a prototype, evaluate it with users, revise the requirements, and repeat. Iteration 1 established the core concept: students move an occluding patch over an image and try to change a classifier prediction while covering less than 10% of the image. It was useful for communicating the idea but used a limited interaction flow and did not provide a defensible evaluation record.

Iteration 2 therefore had four objectives. First, replace demonstration logic with real model inference. Second, broaden the activity so that students can compare images, patch sizes, positions and patch types. Third, record enough anonymous behavioural evidence to answer requirement-specific evaluation questions. Fourth, connect the user activity to measurable learning and usability outcomes without overstating what an occlusion result proves.

## 2. Implemented system

### 2.1 Real model and challenge design

The prototype uses the pretrained MobileNetV3-Small model exposed by Torchvision. Four local images provide different reasoning tasks: a cat emphasises facial features, coffee combines object and context, a rocket tests structural cues, and an astronaut tests the relative influence of a person and the surrounding scene. Every challenge displays the model's unmodified Top-1 and Top-3 predictions before the first attack.

Students drag a square patch, change its side length from 8% to 31% of image width, and select a black, grey or blurred occlusion. Pressing Test attack sends the image identifier and normalised patch parameters to the FastAPI backend. The backend applies the patch to the same 224 by 224 centre crop used for inference, runs the model, and returns the current Top-3 probabilities. An attack is successful only when Top-1 changes and the patch covers less than 10% of the image.

### 2.2 Feedback and interpretation

The result panel reports the original and current labels, current confidence, confidence change for the original class, patch area, patch centre and attempt number. It also gives a short reflection prompt. The wording is deliberately cautious: the interface says that covering a region changed or reduced evidence in that attempt, not that it proves a feature is the model's sole cause. This supports comparison and hypothesis formation while avoiding a causal claim that the simple occlusion test cannot establish.

**Figure 1.** Iteration 2 challenge view after a real occlusion inference.

## 3. Usage recording and data management

The prototype begins with an anonymous participant code, a consent checkbox and a four-question pre-test. A session identifier is generated only after consent. Three related SQLite tables then store the study record. The sessions table stores participant type, timestamps, consent and pre-test answers. The attempts table stores the image, patch position, patch size, patch type, predictions, confidence change, success and elapsed time. The feedback table stores the ten SUS responses, post-test answers, learning gain, four requirement ratings and an optional comment.

The interface includes a Session log that immediately displays recorded attempts. Separate CSV exports are available for sessions, attempts and feedback. Each session is labelled real or synthetic so that the scripted pilot can be filtered out of future student analysis. The system records no names, email addresses or other direct identifiers.

## 4. Requirements-based evaluation design

SUS is retained as a recognised overall usability measure, but it cannot determine whether the learning goal, explanatory feedback or data notice succeeds. Each requirement therefore has its own behavioural evidence and question. The pre-test and post-test use different wording for the same four concepts: model confidence is not a correctness guarantee; position and size both affect occlusion; a recognisable image can still fool a model; and class-defining object features are a reasoned first place to test.

### 4.1 Traceability matrix

| ID | Requirement | Evidence and question | Provisional criterion |
|---|---|---|---|
| R1 | Functional attack workflow | Completion/error log; “The controls reliably let me place an occlusion and receive a result.” | No blocking error and rating at least 4/5 |
| R2 | Learnable and efficient interaction | Time to first result, help requests, relevant SUS items; learnability rating | First valid result within two minutes and rating at least 4/5 |
| R3 | Improved conceptual understanding | Four matched pre/post concepts and moderated explanation | Positive median gain and at least 75% correct post-test answers |
| R4 | Interpretable but cautious feedback | Label/confidence comparison; “The prediction, confidence drop and reflection made the outcome understandable.” | Rating at least 4/5 and correct verbal interpretation |
| R5 | Transparent, anonymous recording | Consent, participant code, exports; “I understood what usage data was recorded and how it would be used.” | Consent before logging, no direct identifiers, rating at least 4/5 |
| R6 | Clear challenge rule | Ask “What counts as a successful attack?” | At least 80% state both Top-1 change and the area limit |

The criteria are provisional targets for formative evaluation, not claims that the current system has already passed. During a moderated real-user study, observed task completion and explanations will be considered alongside ratings. This avoids treating self-report as the only evidence.

## 5. Synthetic formative pilot

### 5.1 Purpose and method

Before recruiting students, six scripted personas were used to exercise the complete workflow. The scenarios represented different levels of machine-learning knowledge, interaction style and accessibility awareness. Each persona completed the pre-test, three or four attacks, the post-test, the ten SUS statements, four requirement questions and an open comment. The attack outputs came from the real model endpoint; the behaviours, ratings and comments were authored scenarios.

This pilot validates technical completeness, data separation and the sensitivity of the evaluation design. It does not estimate student attitudes or usability and must not be described as a study with six participants.

### 5.2 Pipeline results

| Measure | Synthetic pipeline result |
|---|---:|
| Completed sessions | 6 of 6 |
| Logged attacks | 19 |
| Successful attacks under 10% area | 10.5% |
| Mean patch area | 6.18% |
| Mean scripted attempt time | 62.9 seconds |
| Mean scenario SUS score | 82.1 / 100 |
| Mean knowledge gain | +2.17 / 4 |

All six synthetic sessions reached feedback submission and all 19 attempts were recorded, demonstrating that the end-to-end logging pipeline operates. The relatively low attack success rate is useful for design reflection: a challenge should require exploration, but real students may become frustrated if they cannot discover effective regions. The real study should therefore examine success distribution and stopping behaviour rather than using mean success alone.

### 5.3 Requirement signals and indicated revisions

The authored requirement ratings were 4.50 for functionality, 4.33 for learnability, 4.17 for interpretability and 4.17 for data clarity. These values are scenario outputs, not population estimates. Their purpose is to test whether requirement-level analysis produces actionable conclusions.

The walkthrough indicated five revisions to investigate. A side-by-side comparison should let students select two attempts and reason about changed variables. Top-1 and confidence need concise contextual definitions. Keyboard controls or numeric position fields should support precise and accessible patch placement. The recording notice should be repeated near final submission. Finally, the attempt log should gain filtering before a larger evaluation.

## 6. Evaluation improvement across iterations

Iteration 1 evaluated whether the basic game idea could be understood. Iteration 2 evaluates the system at four connected levels. Technical telemetry answers whether the workflow operated. Behavioural measures answer how efficiently it was used. Matched pre/post questions answer whether target concepts changed. SUS, requirement ratings and open comments answer how users perceived the experience. The evidence sources can be triangulated instead of using one general questionnaire for every requirement.

The next iteration should begin with five to eight real student participants in a small formative study. Each participant should complete a short think-aloud task, use at least two images, explain one successful or unsuccessful attack, and complete the questionnaire. Analysis should report individual task completion, median time, error patterns, pre/post differences, SUS distribution, requirement ratings and qualitative themes. Synthetic records must be excluded by the participant-type field.

## 7. Current status and next decision

The prototype is functionally near complete for formative testing: real inference, multiple challenges, responsive interaction, persistent logging, CSV export and the full evaluation instrument are implemented. Desktop and 390-pixel mobile checks showed no horizontal overflow or browser-console errors. The immediate supervisory decision is whether the requirement set and evaluation questions are sufficiently aligned to begin a small real-student study, or whether an additional comparison feature should be implemented first.

## References

Brooke, J. (1996). SUS: A “quick and dirty” usability scale. In P. W. Jordan et al. (Eds.), *Usability Evaluation in Industry*. Taylor & Francis.

Howard, A. et al. (2019). Searching for MobileNetV3. *Proceedings of the IEEE/CVF International Conference on Computer Vision*.

Torchvision. MobileNet V3 model implementation and pretrained weights, accessed locally through the installed PyTorch environment.
