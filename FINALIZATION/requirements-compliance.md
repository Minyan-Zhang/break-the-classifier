# Final Requirements Compliance Matrix

This matrix maps the supplied COMPSCI5086P Chinese guidance to concrete deliverables. It is a project control document, not part of the dissertation main body.

| Requirement | Evidence / deliverable | Status |
|---|---|---|
| Clear research problem, method, evidence, analysis and conclusion | Dissertation Chapters 1-7 | In progress |
| Independent software artefact | `app.py`, `static/`, benchmark and test scripts | In progress |
| Requirements linked to research questions and evaluation questions | Dissertation requirements traceability table and `docs/evaluation-question-matrix.md` | In progress |
| Iterative design and evaluation | Version history, prototype comparison and technical evaluation | In progress |
| Reproducible technical evaluation | Fixed model weights, fixed image set, deterministic transformation levels, CSV/JSON outputs | In progress |
| Critical discussion, limitations and future work | Dissertation Chapters 6-7 | In progress |
| Third-party assets, libraries, models and AI disclosed | `THIRD-PARTY-NOTICES.md`, AI-use declaration draft, references | In progress |
| Human-participant ethics | No new human-participant claims; blank study pack and ethics checklist guidance supplied | Compliant scope |
| Title, declaration, abstract, contents, chapters, references and appendices | Submission-draft DOCX and PDF | In progress |
| Approx. 20 pages and max. 30 main-body pages | Rendered page audit | Pending |
| PDF submission file | `MSc_project_SUBMISSION_DRAFT.pdf` | Pending |
| Source-code ZIP under 230 MB | Excludes `.venv`, caches, databases and generated temporary files | Pending |
| Originality form | Must be obtained, completed and signed by the student | Student action |
| Official course template | Supplied guide says the official Moodle template is authoritative; it was not supplied | Student action |

## Frozen Research Scope

The final technical evaluation answers these questions:

1. How do six human-interpretable image transformations and their severity affect the prediction stability and baseline-class confidence of a fixed MobileNetV3-Small classifier on a fixed demonstration image set?
2. Which transformations cause prediction flips or high-confidence changed predictions at the lowest severity, and how variable are these effects between images?
3. Can a local interactive educational system expose these behaviours while satisfying specified functional, usability-support, accessibility, logging and reproducibility requirements?

The proposed learning-effect question is not treated as answered. It requires prior ethics clearance and genuine participant data.

