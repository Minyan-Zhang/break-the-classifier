from __future__ import annotations

import re
import statistics
from collections import Counter
from pathlib import Path
from shutil import copy2

from docx import Document


REPORT = Path(__file__).resolve().parent
SOURCE = REPORT / "MSc_project_SUBMISSION_DRAFT.docx"
OUTPUT = REPORT / "MSc_project_ACADEMIC_STYLE_REVISED.docx"
AUDIT = REPORT / "academic-style-audit.md"


# These edits replace generic, highly regular prose with project-specific
# argumentation. Numerical findings, citations, tables and declarations remain
# unchanged. Prefix checks make the script fail if it is run against a document
# whose structure no longer matches the reviewed draft.
REVISIONS: dict[int, tuple[str, str]] = {
    21: (
        "Image classifiers can change",
        "A label and confidence score give little indication of how easily an image classifier's decision can be disturbed. Break the Classifier addresses this teaching problem through a local browser laboratory in which a learner edits one visible property of an image and compares the output with the unmodified baseline. The available transformations are occlusion, Gaussian blur, rotation, brightness reduction, contrast reduction and Gaussian noise. Inference is performed by a pinned ImageNet-pretrained MobileNetV3-Small model. The interface reports Top-3 predictions and change in confidence for the baseline class, provides paired Grad-CAM views, and stores anonymous sessions in SQLite. Participant mode is disabled unless the School's ethics procedure has been completed.",
    ),
    22: (
        "The evaluation deliberately separates",
        "Technical evaluation used eight fixed demonstration images, six transformations and five severity settings: 240 transformed inferences in total. Blur produced the largest Top-1 flip rate (60.0%) and the largest mean reduction in baseline-class confidence (26.93 percentage points), whereas brightness produced the lowest flip rate (20.0%). At maximum blur, every baseline prediction changed. The response also depended heavily on the image: the least stable image changed in 25 of 30 trials, but the most stable changed once. Five changed outputs still carried at least 70% confidence, and several severity sequences were non-monotonic. Eight automated tests, API workflow checks and browser inspection supplied separate evidence about implementation and traceability.",
    ),
    23: (
        "The results show",
        "Within this fixed configuration, the artefact makes three otherwise hidden behaviours observable: instability of the predicted class, movement of confidence for a constant reference class, and changes in a coarse attribution map. None of these observations establishes ground-truth accuracy. The evidence is limited to one model and a small heterogeneous image set, so the dissertation makes technical rather than population claims. Learning and usability remain questions for a preregistered participant study conducted only after the required ethical review.",
    ),
    97: (
        "Image classification is one",
        "Image classification is often introduced through a simple exchange: provide an image and receive a label with a percentage. That presentation conceals most of the conditions behind the decision. Texture, pose, illumination, background and a small local region may all affect the scores, yet none is apparent in the final label. For a student, the difficulty is therefore practical as well as conceptual. Model limitations should be visible and testable without first requiring an adversarial-attack pipeline or the interpretation of tensors.",
    ),
    98: (
        "Robustness research has shown",
        "Two bodies of robustness work motivate the interaction. Optimised adversarial perturbations are chosen against a model, while blur, noise or lighting changes may arise without optimisation. They should not be treated as equivalent attacks, but both can preserve the subject matter of an image for a person while changing the model output. I used that mismatch as the central experimental action: alter one understandable image property, retain the clean output as a reference, and inspect how the class ranking and confidence move.",
    ),
    99: (
        "The supervisor-provided project examples",
        "The two reports supplied by the supervisor were useful chiefly for their process: begin with a failure mode, turn it into an interaction, test the interaction against requirements, and revise it. My first low-fidelity concept covered an image with a movable patch. That idea survived, but an occlusion-only prototype offered too little comparative evidence. The completed artefact therefore includes six transformations, fixed experimental components, distinct self-test and participant records, and a benchmark that can be rerun from source.",
    ),
    101: (
        "Students need a way",
        "The design problem was to keep the behaviour tangible without reducing it to a game-like claim that the model had been 'defeated'. Research notebooks expose detailed model behaviour but assume programming and offer little guidance for repeated visual comparison. A mock interface is easier to approach but cannot support empirical claims if its outputs are invented. Break the Classifier therefore had to join real inference, understandable image changes, explicit confidence semantics, explanation and persistent evidence in one small local application.",
    ),
    113: (
        "A separate human-computer interaction question",
        "Whether the laboratory improves conceptual understanding is intentionally outside the answered research questions. Resolving it requires approved recruitment and authentic participant responses. The questionnaire and data fields are implemented so that such a study can be run later, but the present conclusions use only benchmark, software-test and browser evidence.",
    ),
    122: (
        "The evaluated artefact uses",
        "Evaluation is restricted to one pretrained network and eight heterogeneous demonstration images. For each image, the clean Top-1 output is the reference. A 'prediction flip' records only that the transformed Top-1 differs from this reference; it says nothing about which label is correct. The interface uses 'attack' as an accessible name for the activity, although only occlusion has an interactively chosen position and no benchmark transformation is gradient-optimised. Accordingly, the contribution is a robustness exploration, not a security assessment or a novel attack algorithm.",
    ),
    127: (
        "A convolutional image classifier",
        "A convolutional classifier maps image structure to one logit for each class, after which softmax converts the logits into values that sum to one. Interfaces commonly call the largest value confidence. Its meaning is narrower than that label suggests: it depends on the model, preprocessing and closed class vocabulary, and is not the probability that a visible object has been identified correctly. Guo et al. (2017) define calibration through agreement between stated confidence and empirical correctness and show that modern networks may be miscalibrated. For this reason, Break the Classifier displays model confidence and change relative to the clean class; it does not translate a changed prediction into an error without a ground-truth label.",
    ),
    130: (
        "Goodfellow, Shlens and Szegedy",
        "Goodfellow, Shlens and Szegedy (2015) define adversarial examples as intentionally constructed inputs that elicit an incorrect model output, frequently with high confidence, and introduce the fast gradient sign method. Brown et al. (2017) show that an optimised, targeted patch can generalise across transformations and physical presentation. The manipulations in this dissertation serve a different purpose. They are visible and directly controlled rather than optimised towards a target class. This lowers the barrier for beginners, but it also prevents any claim that the selected transformation is an efficient or optimal attack.",
    ),
    131: (
        "Common-corruption work provides",
        "The benchmark design is closer to common-corruption evaluation. ImageNet-C and ImageNet-P organise corruption families into five severity levels and include noise, blur, brightness, contrast and geometric effects (Hendrycks and Dietterich, 2019). Those benchmarks calculate accuracy-based measures over large labelled datasets. My eight-image set is unlabelled and was assembled for demonstration, so I measure disagreement with the clean prediction instead. Calling this quantity corruption error would imply ground truth that the experiment does not contain.",
    ),
    136: (
        "Grad-CAM uses gradients",
        "Grad-CAM weights convolutional activation maps using the gradients for a selected class, producing a coarse class-discriminative localisation without retraining (Selvaraju et al., 2017). Both maps in the application are calculated for the clean baseline class. Keeping the target fixed isolates a useful comparison: how evidence for that same class is distributed before and after a transformation. Targeting each image's current Top-1 would mix two changes, the input and the class being explained.",
    ),
    137: (
        "Attribution images carry",
        "A heatmap can look more authoritative than it is. It is neither a segmentation mask nor proof of causal reasoning, and its apparent precision may be misleading. The interface therefore calls Grad-CAM 'model evidence', states the target class, and places the clean and transformed maps beside their numerical outputs. Attribution is presented as material for inspection, not as the final explanation of a prediction.",
    ),
    143: (
        "The gap is therefore",
        "The identified gap is a combination of features rather than a missing algorithm. Existing approaches do not, in one beginner-facing local workflow, combine real inference, multiple interpretable transformations, careful confidence language, paired attribution, traceable sessions, deterministic technical results and an enforceable participant boundary. I evaluate the result as a software and empirical design artefact, not as a classifier or defence contribution.",
    ),
    146: (
        "The project follows an iterative",
        "I treated each prototype as a test of a specific uncertainty rather than as an item in a chronological diary. The questions changed as the artefact matured: could a movable patch communicate local sensitivity; would real inference make the interaction credible; could repeated observations be retained; was one transformation enough for comparative analysis; and could the resulting claims be reproduced without crossing the ethics boundary? Requirements were revised when an iteration exposed a weakness, and the next version was evaluated against the revised criteria.",
    ),
    149: (
        "The initial low-fidelity design",
        "The wireframe established the inspect-manipulate-result sequence. Version 1 made the patch movable but returned mock values, which was enough to evaluate layout only. Version 2 connected four images to MobileNetV3-Small and added patch materials, sessions, questions and CSV export. Scripted records were used to exercise those fields, never as participant evidence. In the final iteration I replaced the patch-specific attempt model with six transformations, doubled the image set, pinned the weights, added paired Grad-CAM and introduced record provenance plus an ethics guard. The 240-trial script then supplied a fixed technical evaluation for that implementation.",
    ),
    151: (
        "Requirements were derived",
        "Five sources shaped the requirements: the agreed project aim, supervisor feedback, two example dissertations, primary robustness and explanation papers, and direct inspection of the evolving prototype. The example reports informed process and structure rather than technical claims. Numerical statements in this dissertation can be traced to the benchmark CSV; browser statements refer to the tested v3 workflow. Synthetic records retain their provenance label and are excluded from the reported empirical results.",
    ),
    152: (
        "The University of Glasgow School",
        "The School of Computing Science requires projects involving participants to complete its checklist and obtain approval where applicable before evaluation starts (University of Glasgow, 2026b). I had no evidence of completed approval or genuine recruitment when finalising this evaluation. Participant analysis was therefore excluded. Development self-tests demonstrate storage and workflow behaviour only, while Appendix E preserves the proposed materials for later supervisor and ethics review.",
    ),
    154: (
        "The primary audience is",
        "The intended user is a student who knows that classifiers map images to labels but may still conflate confidence, correctness, calibration, robustness and explanation. No programming is required during use. A learner can operate the local browser interface with mouse, touch or keyboard-accessible controls; a tutor can use the technical-study view to connect a single experiment with aggregate results. The same artefact therefore supports individual exploration and a supervised demonstration, although neither use has yet been evaluated with participants.",
    ),
    155: (
        "Three usage goals shape",
        "Design decisions were organised around clarity, agency and traceability. Clarity led to aligned images and explicit baseline language. Agency led to selectable images, transformations, severities and patch position. Traceability led to session history and structured export. Because comparison is repeated throughout a session, I kept the interface dense and task-focused rather than treating the project as a decorative game screen.",
    ),
    162: (
        "The supervisor requested different questions",
        "A point raised in supervision was that different requirements need different evaluation questions. A total usability score cannot reveal whether a problem lies in image comparison, severity controls, explanation or history. I therefore paired each major requirement with its own statement and an observable check. R1 concerns comparison of images; R2, interpretation of severity; R3, separation of confidence from correctness; R4, inspection through Grad-CAM; and R5, traceability through history. Ratings are supporting evidence rather than substitutes for behaviour.",
    ),
    163: (
        "SUS remains a separate",
        "SUS is retained as a separate ten-item measure of perceived usability for a future approved study (Brooke, 1996). The matched pre/post items address intended concepts, not interface preference, and the open questions solicit useful, confusing and improvable aspects. Storing these instruments separately prevents a convenient but invalid single score from blending usability, learning and requirement satisfaction.",
    ),
    165: (
        "The benchmark crosses eight",
        "The fixed design contains 8 images x 6 transformations x 5 severities, giving 240 trials. Images are included demonstration files from scikit-image. Each unmodified image is first processed with the selected weight recipe to establish its reference class and confidence; transformed versions then pass through the identical pipeline. The occlusion is a centred black square, global transforms use fixed parameter mappings, and Gaussian noise uses seed 5086. The experiment is small by design so that an assessor can rerun every trial.",
    ),
    168: (
        "Let f(x) be",
        "For image x, let f(x) denote the model's softmax vector and let c0 = argmax f(x) be the clean reference class. Applying transformation t at severity s gives T_t(x,s). A flip is recorded when argmax f(T_t(x,s)) differs from c0. Confidence change is measured for the fixed reference class as 100[f(x)c0 - f(T_t(x,s))c0] percentage points; negative values indicate that the transformation increased confidence in c0. A changed output is flagged as high-confidence when its new maximum softmax value is at least 0.70.",
    ),
    169: (
        "For each transformation the analysis",
        "Each transformation contributes 40 trials. I report its flip rate, mean reference-class confidence drop, high-confidence-change rate, number of affected images and median first-flip severity among those affected images. Severity curves average across the eight images, while per-image counts expose variation hidden by the average. Inferential tests and confidence intervals would imply sampling from a defined population; because this is a fixed demonstration set, the analysis remains descriptive and preserves all trial rows for inspection.",
    ),
    171: (
        "Internal validity is supported",
        "The interactive endpoint and benchmark import the same transformation and inference functions, limiting disagreement between what users see and what the script measures. Reproduction is further supported by named weights, an included image set, a fixed noise seed and trial-level CSV. Terminology protects construct validity: the principal outcome is a prediction flip, not an error. External validity remains narrow because eight images, one architecture and unmatched perceptual severity cannot represent the wider image-classification setting.",
    ),
    176: (
        "The low-fidelity concept separated",
        "The wireframe separated the image workspace, attack controls and result area, allowing the basic interaction to be discussed before model integration. Version 1 implemented the movable patch with mock numbers; it tested whether the layout made sense, not whether the classifier was vulnerable. Real inference and local records arrived in version 2. That iteration exposed two substantive problems: occlusion alone offered a weak basis for comparison, and realistic scripted records could later be mistaken for participant responses unless provenance was part of the schema.",
    ),
    177: (
        "Version 3 responds directly",
        "Version 3 addresses both findings. Transform selection is explicit, a shared severity control maps to documented physical parameters, and the technical-study view exposes the fixed benchmark. I generalised the database from patch fields to transformation plus parameter JSON. Record type is constrained to self-test, synthetic or approved participant; the final category is rejected unless an environment flag is intentionally enabled. Result language was also changed from 'correct/incorrect' to 'baseline/current prediction'.",
    ),
    181: (
        "The architecture is deliberately",
        "The application is local and has no frontend build step. A vanilla HTML/CSS/JavaScript client handles interaction; FastAPI validates requests and exposes challenge, prediction, explanation, history, feedback, summary and export routes. A shared Python module performs image transformations and data-URL encoding. Torchvision supplies the network, weight metadata and preprocessing, and SQLite stores the three record types. The benchmark script imports the same inference functions, writes CSV/JSON and charts, and makes those outputs available to the technical-study view.",
    ),
    182: (
        "This structure keeps ownership",
        "These boundaries prevent several convenient shortcuts. The browser never invents a model score or research metric. HTTP handlers do not contain presentation layout, and transformation code can be tested without starting a server. Benchmark execution neither depends on a running API nor writes usage sessions. As a result, technical evidence is generated independently from interaction records while still exercising the same model path.",
    ),
    184: (
        "The model is created",
        "Inference uses MobileNet_V3_Small_Weights.IMAGENET1K_V1 in evaluation mode. Its torchvision recipe resizes the shorter side to 256 pixels, centre-crops to 224 x 224, scales channels to [0,1], and applies the documented ImageNet normalisation. Labels come from the same metadata object. I used a re-entrant lock around inference because Grad-CAM registers forward and backward hooks; concurrent requests must not interleave those temporary states.",
    ),
    185: (
        "Clean predictions are cached",
        "The clean result for each image ID is cached. On a transformed request, the backend retrieves that reference class, edits the original-resolution image, applies the standard preprocessing and returns the Top-3 probabilities. Confidence drop is calculated by indexing the transformed probability vector at the fixed clean class. The server also returns the actual transformed image, avoiding a mismatch in which CSS shows one effect while the model receives different pixels.",
    ),
    188: (
        "Normalisation supports a common",
        "A common [0,1] severity value simplifies interaction but does not make transforms perceptually equivalent. At 0.6, for example, occlusion covers a square with a 26% side length while rotation uses 21 degrees; blur and noise use different units again. The label beside the slider therefore changes with the transform, and benchmark rows retain both normalised severity and the physical parameter. Cross-transform charts are convenient summaries, not evidence of equal disturbance.",
    ),
    192: (
        "The final desktop layout",
        "The desktop laboratory has three functional zones. Image and transform selection sit in the upper toolbar. The centre aligns the unmodified and transformed images using stable aspect ratios. Controls on the right explain the active transform and expose severity, relevant parameters and the two model commands. Beneath them, the result band gives baseline Top-1, current Top-1, confidence change for the baseline class and the defined outcome; Top-3 lists reveal close rank exchanges that a single label would hide.",
    ),
    196: (
        "The same clean class index",
        "Both heatmaps target the cached clean class. The endpoint returns its label, two JPEG data URLs and a limitation statement, after which the client places each map below the corresponding input. I kept this implementation deliberately narrow: it visualises one established method and does not claim to improve its faithfulness or adjudicate between explanation techniques.",
    ),
    199: (
        "Every successful prediction inserts",
        "An attempt is committed before a successful prediction response is returned. History parsing reconstructs the parameter JSON, and the client refreshes the table after every run. Exports can be limited by record type and session UUID. This sequence fixes the earlier failure in which repeated experiments appeared not to enter Results: v3 associates every row with the active session, assigns its attempt number, then reloads history only after insertion succeeds.",
    ),
    201: (
        "The system does not request",
        "No screen asks for a name, email address, demographic detail, IP address or device fingerprint. Starting the application creates a self-test and explains that local records are not participant data. Requests for the approved-participant type receive HTTP 403 unless BTC_ETHICS_APPROVED=1 is present. This guard cannot replace review or consent, but it prevents an ordinary interface action from converting development activity into an apparently approved study.",
    ),
    205: (
        "Browser inspection at",
        "I inspected the completed workflow at 1440 x 900 and 390 x 844. At both sizes, document scroll width matched client width, so the page itself did not overflow horizontally; only the mobile tab strip scrolls by design. These checks establish responsive behaviour, not full accessibility. Keyboard-only navigation, screen-reader output and use by disabled participants were not evaluated and remain open work.",
    ),
    207: (
        "The source package can run",
        "The submitted source runs under Python with packages listed in requirements.txt, with Uvicorn serving 127.0.0.1:8770. README commands invoke the virtual-environment interpreter directly so that PowerShell's script policy does not block activation. The same guide records the ProxyError/WinError 10061 encountered during setup and explains how to inspect a stale pip proxy. It does not advise overriding a managed institutional network configuration.",
    ),
    210: (
        "Evaluation combines four evidence",
        "Four evidence streams were kept distinct: fixed model trials, unit tests for transformations and scoring, API tests for storage and integrity constraints, and browser inspection of the complete interaction. Together they answer the technical research questions without treating developer self-tests as participant responses. After the transformation code was frozen, I reran the benchmark from source and retained its trial and summary files in the submission package.",
    ),
    214: (
        "Several clean labels are not",
        "Some clean outputs are visibly questionable. That fact limits the experiment but does not invalidate the chosen stability metric, which asks whether a transformation changes the model's own starting decision. The astronaut, for example, begins as 'torch'; a later class is still counted as a flip, not as a newly introduced error. An accuracy claim would require verified labels, an explicit sampling scheme and a defensible mapping to the ImageNet vocabulary.",
    ),
    220: (
        "Blur is the most disruptive",
        "Across the selected mappings, blur is the strongest transformation on both aggregate measures: 24 of 40 Top-1 outputs change and mean confidence in the clean class falls by 26.93 points. Every image changes at least once under blur. Occlusion and noise each flip 40.0% of trials, although occlusion has the larger mean reference-class drop and includes two high-confidence changes. Brightness produces the fewest flips and smallest mean decrease. These rankings describe this image set and parameterisation; they are not a universal ordering of attack strength.",
    ),
    227: (
        "Mean confidence decrease generally",
        "For blur, occlusion, rotation and noise, average loss of confidence in the clean class tends to grow with severity. The first severity level nevertheless raises that confidence on average for blur (-1.69 points), rotation (-7.89), brightness (-0.57) and contrast (-2.68). The negative sign does not indicate improved correctness; it records movement towards the model's original choice. This behaviour justified keeping signed values and full trajectories in the interface instead of reducing an attempt to success or failure.",
    ),
    230: (
        "The range from one",
        "Image effects are substantial: total flips range from one to 25, wider than several gaps between transformation averages. High clean confidence sometimes accompanies stability, as for camera and coffee, but it is not sufficient to explain it. Motorcycle changes rarely despite losing 16.4 confidence points on average, while rocket starts at 22.36% and changes frequently with a comparatively small mean drop, suggesting close competing classes. Aggregate robustness scores should therefore be read alongside image composition and per-image traces.",
    ),
    232: (
        "Five of 240 trials",
        "Only five trials, 2.08% of the 240, both changed Top-1 and retained at least 70% confidence in the new class. Two came from occlusion, one from blur and two from rotation. This corresponds to 5.0% within occlusion and rotation and 2.5% within blur; brightness, contrast and noise produced none. The events are rare under the selected threshold, but they are sufficient to show that confidence and agreement with the clean decision can diverge. They do not identify which decision is correct.",
    ),
    236: (
        "All eight automated tests passed",
        "All eight automated tests pass in the final package. One defect found during testing concerned database lifecycle management; the connection context was changed to commit or roll back and always close. The real-model API case checks three returned classes, the transformed image, stored transform type and exported CSV fields. A separate endpoint check generated both Grad-CAM data URLs. Appendix D lists the commands and expected outcomes so these claims can be repeated.",
    ),
    238: (
        "A full browser workflow started",
        "The end-to-end browser check created a self-test, answered the concept items, opened the laboratory, selected maximum Gaussian blur, ran inference, generated Grad-CAM and opened Session results. For the cat image, the clean 'tiger cat' output at 49.3% became 'red fox' at 20.6%, and confidence in the clean class fell by 48.9 points. The history table then contained the blur attempt. The browser console remained clear throughout this path.",
    ),
    241: (
        "All ten functional requirements",
        "Implementation evidence exists for all ten functional requirements. F1-F5 are exercised through inference and explanation; F6-F8 through sessions, feedback and export; F9 through the embedded study; and F10 through a negative participant-mode API test. Named inputs and trial files support reproduction, while browser checks support responsive layout and visible traceability. Accessibility is marked partially met because semantic support was inspected but assistive-technology and participant use were not.",
    ),
    244: (
        "RQ1 asks how",
        "For RQ1, the six effects cannot be summarised by one robustness value. Blur changes 60.0% of outputs and produces the largest confidence decline, while brightness has the lowest aggregate flip rate. Occlusion, rotation and noise fall between these cases, and contrast gives the clearest reversal in its severity trajectory. Most transformations become more disruptive as severity rises, but the path depends strongly on the image and is not always monotonic.",
    ),
    245: (
        "The result broadly aligns",
        "This pattern supports the methodological point made by Hendrycks and Dietterich (2019): corruption family and severity need to be reported separately. Direct numerical comparison with ImageNet-C would be misleading because my outcome is stability, not error, and the eight fixed images are not a dataset sample. Here the useful observation is qualitative and inspectable: preserving the apparent subject of an image does not guarantee a stable class ranking, and a mild edit can even increase confidence.",
    ),
    247: (
        "RQ2 concerns which",
        "RQ2 separates how early a transform first changes an image from how many images it eventually affects. Among images that flip, median first-flip severity is 0.30 for noise, 0.40 for brightness, 0.50 for contrast, 0.60 for occlusion, 0.70 for blur and 0.80 for rotation. Brightness illustrates why the denominator matters: it changes only three images, but those few change relatively early. Blur reaches all eight, usually at a later setting. First severity and coverage must therefore be interpreted together.",
    ),
    248: (
        "High-confidence changed predictions occur",
        "Changed predictions retain at least 70% confidence in 2.08% of trials. This is compatible with the warning about confidence in Guo et al. (2017), although the present benchmark has no labels and cannot test calibration. Variation by image is a stronger practical result: clock changes in 83.3% of its trials and camera in 3.3%. Any explanation of vulnerability must name both the transformation and the particular evidence available in the image.",
    ),
    250: (
        "RQ3 is answered positively",
        "Within its stated technical scope, RQ3 is answered by the working artefact and verification evidence. The local interface exposes six real transformation paths, preserves the pixels sent to the model, compares paired attributions, logs every completed attempt and displays the benchmark. Automated and browser tests exercise the principal workflow at desktop and mobile widths, and the packaged scripts recreate the reported numbers. This establishes feasibility for demonstration; it does not yet establish effectiveness in a classroom.",
    ),
    251: (
        "The strongest design improvement",
        "The most important change from v2 is alignment rather than feature count. Image comparison is linked to a visual acceptance check and its own rating. Traceability is linked to the schema, visible history and export. Research integrity is linked to record provenance and a failing participant-mode request when approval is absent. These connections allow a specific requirement to fail independently, which is more informative than asking users whether they generally liked the prototype.",
    ),
    253: (
        "The artefact supports three",
        "Three reasoning tasks are available. Side-by-side inputs support visual comparison. Repeating one transform at different settings supports reasoning about parameters. Holding the explanation target at the clean class supports comparison of evidence and confidence. Session history preserves the sequence, and the technical-study view relates one learner's observation to aggregate trials. Whether learners actually use these affordances as intended remains an empirical question.",
    ),
    254: (
        "Important misconceptions are designed",
        "Several wording choices respond to foreseeable misconceptions. A changed class is defined relative to the baseline rather than labelled a successful deception. Confidence is named as a model output, Grad-CAM carries a limitation statement, and normalised severity is paired with transform-specific units. These choices are part of the educational design, but without approved participant data I cannot claim that they corrected anyone's understanding.",
    ),
    256: (
        "Unlike FGSM or a learned",
        "None of the six transformations is optimised to maximise loss or reach a target class, unlike FGSM or a learned adversarial patch. Interpretability and direct control were prioritised over attack efficiency. This fits the intended student interaction and RQ1, while sharply limiting security conclusions. Occlusion also belongs to a model-inspection tradition, the remaining transforms resemble corruption evaluation, and Grad-CAM adds an attribution view without proving why a class changed.",
    ),
    259: (
        "The main external-validity limitation",
        "External validity is constrained first by scale. Eight demonstration images do not represent ImageNet or the images students might choose, and several clean labels are ambiguous or plainly unsuitable. The experiment also fixes one compact CNN and one preprocessing recipe. A larger CNN or transformer could behave differently. Central occlusion misses positional search, and one seeded noise field cannot describe the variation of a stochastic corruption.",
    ),
    260: (
        "Construct validity is limited",
        "The shared severity scale is another construct limitation. It supports trajectories within a transformation but does not make 0.6 blur perceptually equivalent to 0.6 rotation. A flip may be only a rank exchange between near-tied labels, and it ignores semantic distance between those labels. Mean confidence drop can also be dominated by initially confident images. Keeping trial rows, clean confidences and image-level summaries makes these issues visible but cannot remove them.",
    ),
    262: (
        "Human validity remains untested",
        "No claim about usability or learning can be drawn from self-tests. A SUS score entered by the developer or a scripted persona is not a population result. The proposed four-question concept measure may also be too short and susceptible to ceiling effects. An approved study should first pilot wording, preregister exclusions and analysis, and report paired responses and qualitative themes rather than relying on a single average.",
    ),
    264: (
        "The project illustrates why",
        "Record provenance became an ethical design issue after scripted feedback was used to test v2. Without a constrained type, such rows could later be aggregated with real participants. The v3 schema and filtered export reduce that risk at the data level. Language created a similar problem: 'attack successful' suggested a ground-truth failure that the experiment could not establish. Replacing it with an explicit baseline comparison made the interface consistent with the metric.",
    ),
    265: (
        "The application is educational",
        "Although the activity is low risk, recruitment, consent, retention and withdrawal still require governance. The School procedure assigns responsibility to student and supervisor and may require approval before evaluation. An environment guard, data minimisation and draft materials support that process but cannot stand in for it. The same principle applies to development assistance: AI and third-party contributions are disclosed because they materially shaped both software and documentation.",
    ),
    268: (
        "Break the Classifier was developed",
        "Break the Classifier turns an initially simple occlusion idea into a local laboratory for examining classifier behaviour. The completed artefact joins a pinned MobileNetV3-Small model, six visible transformations, paired Grad-CAM, traceable anonymous sessions and an embedded benchmark in one responsive interface. Its development followed a requirement-evidence loop: limitations found in each prototype changed the next design and the questions used to assess it.",
    ),
    269: (
        "The 240-trial benchmark shows",
        "In the 240 fixed trials, blur is the most disruptive selected transform and brightness the least by flip rate. Responses vary substantially across both images and severity, mild changes sometimes raise confidence in the clean class, and five changed outputs remain at or above 70% confidence. These observations answer RQ1 and RQ2 only for the documented configuration. Passing tests, browser checks and reproducible scripts provide the corresponding technical answer to RQ3.",
    ),
    270: (
        "The project does not claim",
        "The contribution is not a new attack, defence, accuracy estimate or demonstrated learning intervention. It is an inspectable teaching and experimentation artefact whose claims stop where the evidence stops. Technical results are reproducible from retained trial rows; participant conclusions are deferred; and the proposed study remains clearly marked as unapproved. That boundary is central to the quality of the work, not an omission to be hidden.",
    ),
}


def set_paragraph_text(paragraph, text: str) -> None:
    # Body paragraphs in the selected range contain no fields or inline images.
    paragraph.text = text


def metrics(path: Path) -> dict[str, object]:
    doc = Document(path)
    body = "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
    words = re.findall(r"\b[A-Za-z][A-Za-z'-]*\b", body)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if len(s.split()) >= 3]
    lengths = [len(re.findall(r"\b[A-Za-z][A-Za-z'-]*\b", s)) for s in sentences]
    openings = Counter(" ".join(re.findall(r"[A-Za-z]+", s.lower())[:3]) for s in sentences)
    repeated_openings = sum(count - 1 for phrase, count in openings.items() if phrase and count > 1)
    stock = [
        "this project", "the project", "the system", "the results show",
        "it is important", "therefore", "deliberately", "in conclusion",
    ]
    lowered = body.lower()
    return {
        "words": len(words),
        "sentences": len(sentences),
        "mean_sentence_words": round(statistics.mean(lengths), 2),
        "sentence_length_sd": round(statistics.pstdev(lengths), 2),
        "sentences_over_35_words": sum(length > 35 for length in lengths),
        "repeated_three_word_openings": repeated_openings,
        "stock_phrase_hits": sum(lowered.count(phrase) for phrase in stock),
    }


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    copy2(SOURCE, OUTPUT)
    document = Document(OUTPUT)
    for index, (expected, replacement) in REVISIONS.items():
        paragraph = document.paragraphs[index]
        if not paragraph.text.startswith(expected):
            raise RuntimeError(
                f"Paragraph {index} changed; expected prefix {expected!r}, "
                f"found {paragraph.text[:80]!r}"
            )
        set_paragraph_text(paragraph, replacement)

    properties = document.core_properties
    properties.title = "Break the Classifier: academically revised MSc dissertation"
    properties.subject = "Project-specific academic style revision"
    properties.comments = (
        "Revised for specificity, argument quality and readability. "
        "AI-use disclosure retained."
    )
    document.save(OUTPUT)

    before = metrics(SOURCE)
    after = metrics(OUTPUT)
    rows = [
        "# Academic style audit",
        "",
        "This is a linguistic editing audit, not an AI detector or plagiarism database check.",
        "It measures visible prose features and records the scope of revision.",
        "",
        "| Metric | Before | After |",
        "|---|---:|---:|",
    ]
    for key in before:
        rows.append(f"| {key.replace('_', ' ')} | {before[key]} | {after[key]} |")
    rows.extend([
        "",
        f"Rewritten body paragraphs: {len(REVISIONS)}.",
        "",
        "Protected content: numerical results, citations, tables, figures, references, identity placeholders, originality declaration and generative-AI disclosure.",
        "",
        "Student review remains required. The submitted prose must reflect the student's own understanding, project diary and permitted use of assistance.",
    ])
    AUDIT.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(OUTPUT)
    print(AUDIT)


if __name__ == "__main__":
    main()
