const knowledgeQuestions = [
  {
    id: "confidence",
    text: "Does a high confidence score guarantee that a prediction is correct?",
    options: [
      ["guarantee", "Yes"],
      ["not_guarantee", "No, confidence is not correctness"],
    ],
  },
  {
    id: "severity",
    text: "How must confidence change as transformation severity increases?",
    options: [
      ["always_linear", "It must change linearly"],
      ["can_be_nonlinear", "It can change non-linearly"],
    ],
  },
  {
    id: "explanation",
    text: "What does a Grad-CAM heatmap show?",
    options: [
      ["causal_proof", "A causal proof"],
      ["model_evidence_not_causality", "Model evidence, not causal proof"],
    ],
  },
  {
    id: "robustness",
    text: "Is one transformation equally harmful to every image?",
    options: [
      ["same_for_all", "Yes"],
      ["varies_by_image_and_transform", "No, effects vary by image and transform"],
    ],
  },
];

const susStatements = [
  "I think that I would like to use this system frequently.",
  "I found the system unnecessarily complex.",
  "I thought the system was easy to use.",
  "I think that I would need technical support to use this system.",
  "I found the functions were well integrated.",
  "I thought there was too much inconsistency in this system.",
  "I imagine most people would learn to use this system quickly.",
  "I found the system cumbersome to use.",
  "I felt confident using the system.",
  "I needed to learn a lot before I could use this system.",
];

const requirementStatements = [
  ["R1", "The original and transformed images were easy to compare."],
  ["R2", "The controls made attack severity understandable."],
  ["R3", "The result panel clearly separated confidence from correctness."],
  ["R4", "The explanation view helped me inspect model evidence."],
  ["R5", "The session log made my experiments traceable."],
];

const state = {
  challenges: [],
  transforms: {},
  challengeId: null,
  transformType: "occlusion",
  sessionId: null,
  attemptNo: 0,
  sessionStarted: 0,
  patchX: 0.5,
  patchY: 0.5,
  lastResult: null,
};


function getElement(id) {
  return document.getElementById(id);
}


function addTableCell(row, text) {
  const cell = document.createElement("td");
  cell.textContent = text;
  row.appendChild(cell);
  return cell;
}


function renderKnowledgeQuestions(containerId, prefix) {
  const container = getElement(containerId);
  container.innerHTML = "";

  for (const question of knowledgeQuestions) {
    const fieldset = document.createElement("fieldset");
    fieldset.className = "question";

    const legend = document.createElement("legend");
    legend.textContent = question.text;
    fieldset.appendChild(legend);

    for (const option of question.options) {
      const value = option[0];
      const text = option[1];
      const label = document.createElement("label");
      label.className = "radio-row";

      const input = document.createElement("input");
      input.type = "radio";
      input.name = prefix + "-" + question.id;
      input.value = value;
      input.required = true;

      const span = document.createElement("span");
      span.textContent = text;

      label.appendChild(input);
      label.appendChild(span);
      fieldset.appendChild(label);
    }
    container.appendChild(fieldset);
  }
}


function readKnowledgeAnswers(prefix) {
  const answers = {};
  for (const question of knowledgeQuestions) {
    const name = prefix + "-" + question.id;
    const checked = document.querySelector('input[name="' + name + '"]:checked');
    if (checked) {
      answers[question.id] = checked.value;
    } else {
      answers[question.id] = "";
    }
  }
  return answers;
}


function createRatingRow(name, statement) {
  const row = document.createElement("div");
  row.className = "rating-row";

  const text = document.createElement("span");
  text.textContent = statement;
  row.appendChild(text);

  const choices = document.createElement("div");
  choices.setAttribute("aria-label", "Rating for " + statement);
  for (let value = 1; value <= 5; value += 1) {
    const label = document.createElement("label");
    const input = document.createElement("input");
    const number = document.createElement("span");

    input.type = "radio";
    input.name = name;
    input.value = String(value);
    input.required = true;
    number.textContent = String(value);

    label.appendChild(input);
    label.appendChild(number);
    choices.appendChild(label);
  }

  row.appendChild(choices);
  return row;
}


function renderRatings() {
  const susContainer = getElement("sus-questions");
  susContainer.innerHTML = "";
  for (let index = 0; index < susStatements.length; index += 1) {
    const row = createRatingRow("sus-" + index, susStatements[index]);
    susContainer.appendChild(row);
  }

  const requirementContainer = getElement("requirement-questions");
  requirementContainer.innerHTML = "";
  for (const requirement of requirementStatements) {
    const id = requirement[0];
    const statement = requirement[1];
    const row = createRatingRow("req-" + id, id + ": " + statement);
    requirementContainer.appendChild(row);
  }
}


async function sendRequest(url, options) {
  let settings = options;
  if (!settings) {
    settings = {};
  }
  if (!settings.headers) {
    settings.headers = {};
  }
  settings.headers["Content-Type"] = "application/json";

  const response = await fetch(url, settings);
  if (response.ok) {
    return response.json();
  }

  let message = "Request failed (" + response.status + ")";
  try {
    const body = await response.json();
    if (body.detail) {
      message = body.detail;
    }
  } catch (error) {
    // The status code above is enough when the response is not JSON.
  }
  throw new Error(message);
}


function showError(elementId, error) {
  const box = getElement(elementId);
  box.textContent = error.message;
  box.hidden = false;
}


function hideError(elementId) {
  getElement(elementId).hidden = true;
}


async function loadConfiguration() {
  try {
    const data = await sendRequest("/api/challenges");
    state.challenges = data.challenges;
    state.transforms = data.transforms;

    const challengeSelect = getElement("challenge-select");
    challengeSelect.innerHTML = "";
    for (const challenge of data.challenges) {
      const option = document.createElement("option");
      option.value = challenge.id;
      option.textContent = challenge.title;
      challengeSelect.appendChild(option);
    }

    if (data.challenges.length > 0) {
      state.challengeId = data.challenges[0].id;
    }

    const transformTabs = getElement("transform-tabs");
    transformTabs.innerHTML = "";
    for (const transformId in data.transforms) {
      const transform = data.transforms[transformId];
      const button = document.createElement("button");
      button.type = "button";
      button.dataset.transform = transformId;
      button.textContent = transform.name;
      if (transformId === state.transformType) {
        button.classList.add("active");
      }
      transformTabs.appendChild(button);
    }

    getElement("model-state").textContent = "Model ready";
    getElement("model-state").classList.add("ready");
    updateChallenge();
    updateTransform();
    loadBenchmark();
  } catch (error) {
    getElement("model-state").textContent = "Model unavailable";
    showError("setup-error", new Error(error.message + ". Check the VS Code terminal."));
  }
}


async function loadBenchmark() {
  const tableBody = getElement("benchmark-body");
  try {
    const data = await sendRequest("/benchmark-summary.json");
    tableBody.innerHTML = "";

    for (const item of data.summary) {
      const row = document.createElement("tr");
      let transformName = item.transform_type;
      if (state.transforms[item.transform_type]) {
        transformName = state.transforms[item.transform_type].name;
      }
      addTableCell(row, transformName);
      addTableCell(row, item.flip_rate_percent.toFixed(1) + "%");
      addTableCell(row, item.mean_confidence_drop_pp.toFixed(1) + " pp");
      addTableCell(row, item.images_flipped + "/8");
      tableBody.appendChild(row);
    }
  } catch (error) {
    tableBody.innerHTML = '<tr><td colspan="4">Run scripts/run_benchmark.py to generate this table.</td></tr>';
  }
}


function getCurrentChallenge() {
  for (const challenge of state.challenges) {
    if (challenge.id === state.challengeId) {
      return challenge;
    }
  }
  return null;
}


function updateChallenge() {
  const challenge = getCurrentChallenge();
  if (!challenge) {
    return;
  }

  getElement("challenge-title").textContent = challenge.title;
  getElement("challenge-prompt").textContent = challenge.prompt;
  getElement("original-image").src = challenge.image_url;
  getElement("transformed-image").removeAttribute("src");
  getElement("preview-empty").hidden = false;
  getElement("baseline-label").textContent = challenge.baseline[0].label;
  getElement("baseline-confidence").textContent =
    challenge.baseline[0].confidence.toFixed(1) + "% confidence";
  resetResult();
}


function updateTransform() {
  const transform = state.transforms[state.transformType];
  if (!transform) {
    return;
  }

  const buttons = document.querySelectorAll("[data-transform]");
  for (const button of buttons) {
    if (button.dataset.transform === state.transformType) {
      button.classList.add("active");
    } else {
      button.classList.remove("active");
    }
  }

  getElement("transform-name").textContent = transform.name;
  getElement("transform-description").textContent = transform.description;
  getElement("severity-label").textContent = transform.severity_label;

  if (state.transformType === "occlusion") {
    getElement("occlusion-controls").hidden = false;
    getElement("patch-preview").hidden = false;
  } else {
    getElement("occlusion-controls").hidden = true;
    getElement("patch-preview").hidden = true;
  }

  updateSeverity();
  resetResult();
}


function getSeverity() {
  return Number(getElement("severity").value) / 100;
}


function updateSeverity() {
  getElement("severity-readout").textContent = getElement("severity").value + "%";
  if (state.transformType !== "occlusion") {
    return;
  }

  const side = 8 + getSeverity() * 30;
  const patch = getElement("patch-preview");
  patch.style.width = side + "%";
  patch.style.height = side + "%";
  patch.style.left = state.patchX * 100 + "%";
  patch.style.top = state.patchY * 100 + "%";
  patch.className = "patch-preview " + getElement("patch-type").value;
}


function getTransformParameters() {
  if (state.transformType === "occlusion") {
    return {
      x: state.patchX,
      y: state.patchY,
      patch_type: getElement("patch-type").value,
    };
  }
  return {};
}


function resetResult() {
  state.lastResult = null;
  getElement("current-label").textContent = "Run an experiment";
  getElement("current-confidence").textContent = "-";
  getElement("confidence-drop").textContent = "-";
  getElement("outcome").textContent = "Not tested";
  getElement("outcome").className = "";
  getElement("outcome-note").textContent =
    "Prediction stability is measured relative to the baseline.";
  getElement("top-three").innerHTML = "";
  getElement("show-explanation").disabled = true;
  getElement("cam-comparison").hidden = true;
}


function showTopThree(items) {
  const container = getElement("top-three");
  container.innerHTML = "";

  const heading = document.createElement("h3");
  heading.textContent = "Current Top-3";
  container.appendChild(heading);

  for (let index = 0; index < items.length; index += 1) {
    const item = items[index];
    const row = document.createElement("div");
    const label = document.createElement("span");
    const confidence = document.createElement("strong");
    label.textContent = index + 1 + ". " + item.label;
    confidence.textContent = item.confidence.toFixed(1) + "%";
    row.appendChild(label);
    row.appendChild(confidence);
    container.appendChild(row);
  }
}


function showPredictionResult(result) {
  getElement("transformed-image").src = result.transformed_image;
  getElement("preview-empty").hidden = true;
  getElement("current-label").textContent = result.current[0].label;
  getElement("current-confidence").textContent =
    result.current[0].confidence.toFixed(1) + "% confidence";

  const confidenceChange = Math.abs(result.confidence_drop_pp).toFixed(1);
  if (result.confidence_drop_pp >= 0) {
    getElement("confidence-drop").textContent = "-" + confidenceChange + " pp";
  } else {
    getElement("confidence-drop").textContent = "+" + confidenceChange + " pp";
  }

  if (result.prediction_changed) {
    getElement("outcome").textContent = "Prediction changed";
    getElement("outcome").className = "changed";
  } else {
    getElement("outcome").textContent = "Prediction stable";
    getElement("outcome").className = "stable";
  }

  if (result.high_confidence_change) {
    getElement("outcome-note").textContent =
      "Changed prediction remained at least 70% confident.";
  } else {
    getElement("outcome-note").textContent =
      "Measured relative to the unmodified prediction.";
  }

  showTopThree(result.current);
  getElement("show-explanation").disabled = false;
}


async function runTransformation() {
  const button = getElement("run-attack");
  button.disabled = true;
  button.textContent = "Running...";
  hideError("action-error");

  try {
    state.attemptNo += 1;
    const payload = {
      session_id: state.sessionId,
      image_id: state.challengeId,
      transform_type: state.transformType,
      severity: getSeverity(),
      parameters: getTransformParameters(),
      attempt_no: state.attemptNo,
      elapsed_ms: Date.now() - state.sessionStarted,
    };
    const options = {
      method: "POST",
      body: JSON.stringify(payload),
    };
    const result = await sendRequest("/api/predict", options);
    state.lastResult = result;
    showPredictionResult(result);
    await loadHistory();
  } catch (error) {
    state.attemptNo -= 1;
    showError("action-error", error);
  } finally {
    button.disabled = false;
    button.textContent = "Run transformation";
  }
}


async function showExplanation() {
  const button = getElement("show-explanation");
  button.disabled = true;
  button.textContent = "Generating...";
  hideError("action-error");

  try {
    const payload = {
      image_id: state.challengeId,
      transform_type: state.transformType,
      severity: getSeverity(),
      parameters: getTransformParameters(),
    };
    const options = {
      method: "POST",
      body: JSON.stringify(payload),
    };
    const result = await sendRequest("/api/explain", options);
    getElement("original-cam").src = result.original_cam;
    getElement("transformed-cam").src = result.transformed_cam;
    getElement("cam-comparison").hidden = false;
  } catch (error) {
    showError("action-error", error);
  } finally {
    button.disabled = false;
    button.textContent = "Generate Grad-CAM";
  }
}


function addHistoryRow(tableBody, item) {
  const row = document.createElement("tr");
  addTableCell(row, item.attempt_no);
  addTableCell(row, item.image_id);
  addTableCell(row, item.transform_type);
  addTableCell(row, Math.round(item.severity * 100) + "%");

  const predictionCell = addTableCell(row, item.current_label);
  const confidence = document.createElement("small");
  confidence.textContent = item.current_confidence.toFixed(1) + "%";
  predictionCell.appendChild(confidence);

  addTableCell(row, item.confidence_drop_pp.toFixed(1) + " pp");

  const changedCell = document.createElement("td");
  const tag = document.createElement("span");
  tag.classList.add("result-tag");
  if (item.prediction_changed) {
    tag.classList.add("yes");
    tag.textContent = "Yes";
  } else {
    tag.classList.add("no");
    tag.textContent = "No";
  }
  changedCell.appendChild(tag);
  row.appendChild(changedCell);
  tableBody.appendChild(row);
}


async function loadHistory() {
  if (!state.sessionId) {
    return;
  }

  const data = await sendRequest("/api/history/" + state.sessionId);
  getElement("result-count").textContent = data.attempts.length;

  const tableBody = getElement("history-body");
  tableBody.innerHTML = "";
  if (data.attempts.length === 0) {
    tableBody.innerHTML = '<tr><td colspan="7">No attempts recorded yet.</td></tr>';
    return;
  }

  for (let index = data.attempts.length - 1; index >= 0; index -= 1) {
    addHistoryRow(tableBody, data.attempts[index]);
  }
}


function switchTab(tabName) {
  const tabButtons = document.querySelectorAll(".tab");
  for (const button of tabButtons) {
    if (button.dataset.tab === tabName) {
      button.classList.add("active");
    } else {
      button.classList.remove("active");
    }
  }

  const panels = document.querySelectorAll(".panel");
  for (const panel of panels) {
    if (panel.id === tabName + "-panel") {
      panel.classList.add("active");
    } else {
      panel.classList.remove("active");
    }
  }

  if (tabName === "results") {
    loadHistory();
  }
}


async function handleSetup(event) {
  event.preventDefault();
  hideError("setup-error");

  const participantCode = getElement("participant-code").value;
  const payload = {
    participant_code: participantCode,
    record_type: "self_test",
    local_storage_ack: getElement("storage-ack").checked,
    pre_answers: readKnowledgeAnswers("pre"),
  };

  try {
    const options = {
      method: "POST",
      body: JSON.stringify(payload),
    };
    const result = await sendRequest("/api/sessions", options);
    state.sessionId = result.session_id;
    state.sessionStarted = Date.now();
    state.attemptNo = 0;

    getElement("session-label").textContent = participantCode;
    getElement("download-attempts").href =
      "/api/export/attempts?record_type=self_test&session_id=" +
      encodeURIComponent(state.sessionId);
    getElement("setup-view").hidden = true;
    getElement("app-view").hidden = false;
  } catch (error) {
    showError("setup-error", error);
  }
}


function handleChallengeChange(event) {
  state.challengeId = event.target.value;
  updateChallenge();
}


function handleTransformClick(event) {
  const button = event.target.closest("[data-transform]");
  if (!button) {
    return;
  }
  state.transformType = button.dataset.transform;
  updateTransform();
}


function movePatch(pointer, stage) {
  const rectangle = stage.getBoundingClientRect();
  let x = (pointer.clientX - rectangle.left) / rectangle.width;
  let y = (pointer.clientY - rectangle.top) / rectangle.height;

  if (x < 0) {
    x = 0;
  } else if (x > 1) {
    x = 1;
  }
  if (y < 0) {
    y = 0;
  } else if (y > 1) {
    y = 1;
  }

  state.patchX = x;
  state.patchY = y;
  updateSeverity();
}


function handlePatchPointerDown(event) {
  if (state.transformType !== "occlusion") {
    return;
  }

  const stage = event.currentTarget;
  movePatch(event, stage);
  stage.setPointerCapture(event.pointerId);

  stage.onpointermove = function (pointer) {
    movePatch(pointer, stage);
  };
  stage.onpointerup = function () {
    stage.onpointermove = null;
    stage.onpointerup = null;
  };
}


function readScaleAnswers(prefix, count) {
  const answers = [];
  for (let index = 0; index < count; index += 1) {
    const checked = document.querySelector(
      'input[name="' + prefix + "-" + index + '"]:checked'
    );
    answers.push(Number(checked.value));
  }
  return answers;
}


function readRequirementAnswers() {
  const answers = {};
  for (const requirement of requirementStatements) {
    const id = requirement[0];
    const checked = document.querySelector(
      'input[name="req-' + id + '"]:checked'
    );
    answers[id] = Number(checked.value);
  }
  return answers;
}


async function handleFeedback(event) {
  event.preventDefault();

  const payload = {
    session_id: state.sessionId,
    sus_answers: readScaleAnswers("sus", susStatements.length),
    post_answers: readKnowledgeAnswers("post"),
    requirement_answers: readRequirementAnswers(),
    most_useful: getElement("most-useful").value,
    confusing: getElement("confusing").value,
    suggestion: getElement("suggestion").value,
  };

  try {
    const options = {
      method: "POST",
      body: JSON.stringify(payload),
    };
    const result = await sendRequest("/api/feedback", options);
    const message = getElement("feedback-result");
    message.textContent =
      "Saved locally. SUS " +
      result.sus_score.toFixed(1) +
      "; knowledge score " +
      result.pre_score +
      "/4 to " +
      result.post_score +
      "/4. These are self-test values, not participant-study evidence.";
    message.hidden = false;
  } catch (error) {
    showError("action-error", error);
  }
}


function connectEvents() {
  getElement("setup-form").addEventListener("submit", handleSetup);
  getElement("challenge-select").addEventListener("change", handleChallengeChange);
  getElement("transform-tabs").addEventListener("click", handleTransformClick);
  getElement("severity").addEventListener("input", updateSeverity);
  getElement("patch-type").addEventListener("change", updateSeverity);
  getElement("run-attack").addEventListener("click", runTransformation);
  getElement("show-explanation").addEventListener("click", showExplanation);
  getElement("original-stage").addEventListener("pointerdown", handlePatchPointerDown);
  getElement("feedback-form").addEventListener("submit", handleFeedback);

  const tabs = document.querySelectorAll(".tab");
  for (const button of tabs) {
    button.addEventListener("click", function () {
      switchTab(button.dataset.tab);
    });
  }
}


function startApplication() {
  renderKnowledgeQuestions("pre-questions", "pre");
  renderKnowledgeQuestions("post-questions", "post");
  renderRatings();
  connectEvents();
  loadConfiguration();
}


startApplication();
