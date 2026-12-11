const state = { items: [], current: null };

const taskList = document.querySelector("#task-list");
const taskCount = document.querySelector("#task-count");
const dataset = document.querySelector("#dataset");
const currentTask = document.querySelector("#current-task");
const track = document.querySelector("#track");
const prompt = document.querySelector("#prompt");
const options = document.querySelector("#options");
const viewport = document.querySelector("#echo-viewport");
const response = document.querySelector("#response");
const scoreButton = document.querySelector("#score-button");
const result = document.querySelector("#result");
const resultMark = document.querySelector("#result-mark");
const resultTitle = document.querySelector("#result-title");
const resultDetail = document.querySelector("#result-detail");
const resultJson = document.querySelector("#result-json");

function responseHint(item) {
  if (item.options.length) return `Answer: ${item.options[0].id}`;
  if (item.task_family === "measurement") return "Measurement: 58.5%";
  if (item.atomic_target.includes("line")) return "Endpoints: [0.2, 0.3] to [0.8, 0.7]";
  if (item.atomic_target.includes("frame")) return "Frame index: 12";
  return "Point: [0.51, 0.47]";
}

function renderItem(item) {
  state.current = item;
  dataset.textContent = item.dataset;
  currentTask.textContent = item.task_id;
  track.textContent = `Track ${item.track}`;
  prompt.textContent = item.prompt;
  viewport.dataset.family = item.task_family;
  response.value = "";
  response.placeholder = responseHint(item);
  options.replaceChildren(
    ...item.options.map((option) => {
      const node = document.createElement("span");
      node.className = "option";
      const id = document.createElement("b");
      id.textContent = option.id;
      node.append(id, document.createTextNode(` ${option.text}`));
      return node;
    }),
  );
  document.querySelectorAll(".task-button").forEach((button) => {
    button.setAttribute("aria-current", String(button.dataset.itemId === item.item_id));
  });
  result.dataset.state = "idle";
  resultMark.textContent = "·";
  resultTitle.textContent = "Waiting for a response";
  resultDetail.textContent = "The server applies the same parser used by the Python package.";
  resultJson.textContent = "{ }";
}

function renderTaskList(items) {
  taskCount.textContent = `${items.length} examples`;
  taskList.replaceChildren(
    ...items.map((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "task-button";
      button.dataset.itemId = item.item_id;
      const title = document.createElement("strong");
      title.textContent = item.atomic_target || item.task_family;
      const meta = document.createElement("span");
      meta.textContent = `${item.dataset} · ${item.task_family}`;
      button.append(title, meta);
      button.addEventListener("click", () => renderItem(item));
      return button;
    }),
  );
}

async function scoreResponse() {
  if (!state.current) return;
  scoreButton.disabled = true;
  try {
    const request = await fetch("/api/score", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ item_id: state.current.item_id, response: response.value }),
    });
    const record = await request.json();
    if (!request.ok) throw new Error(record.message || "Scoring request failed");
    const passed =
      record.correct ?? record.within_tolerance ?? record["pck_0.05"] ?? record.valid;
    const linePass = Array.isArray(passed) ? passed.every(Boolean) : Boolean(passed);
    result.dataset.state = linePass ? "pass" : "fail";
    resultMark.textContent = linePass ? "✓" : "×";
    resultTitle.textContent = linePass ? "Scored as a hit" : "Scored as a miss";
    resultDetail.textContent = record.valid
      ? "The response was parsed successfully. Inspect the metric fields below."
      : "The response did not satisfy the required structured format.";
    resultJson.textContent = JSON.stringify(record, null, 2);
  } catch (error) {
    result.dataset.state = "fail";
    resultMark.textContent = "!";
    resultTitle.textContent = "Scoring did not run";
    resultDetail.textContent = error.message;
  } finally {
    scoreButton.disabled = false;
  }
}

async function start() {
  const request = await fetch("/api/items");
  state.items = await request.json();
  renderTaskList(state.items);
  renderItem(state.items[0]);
}

scoreButton.addEventListener("click", scoreResponse);
response.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") scoreResponse();
});

start().catch((error) => {
  resultTitle.textContent = "Demo could not start";
  resultDetail.textContent = error.message;
});
