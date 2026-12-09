const tasksElement = document.querySelector("#tasks");
const messageElement = document.querySelector("#message");
const counterElement = document.querySelector("#counter");
const formElement = document.querySelector("#task-form");
const formTitleElement = document.querySelector("#form-title");
const submitButtonElement = document.querySelector("#submit-button");
const cancelEditElement = document.querySelector("#cancel-edit");
const authPanel = document.querySelector("#auth-panel");
const authForm = document.querySelector("#auth-form");
const authStatus = document.querySelector("#auth-status");
const authEmail = document.querySelector("#auth-email");
const authPassword = document.querySelector("#auth-password");
const authName = document.querySelector("#auth-name");
const authConfirm = document.querySelector("#auth-confirm");
const authSubmit = document.querySelector("#auth-submit");
const authSwitch = document.querySelector("#auth-switch");
const workspace = document.querySelector("#workspace");
const assignee = document.querySelector("#assignee");
const logoutButton = document.querySelector("#logout");

const labels = { once: "חד-פעמית", daily: "יומית", weekly: "שבועית" };

let currentTasks = [];
let editingTaskId = null;
let registering = false;

async function request(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    ...options,
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const error = new Error(
      response.status === 422 && Array.isArray(body.detail)
        ? "חלק מהפרטים אינם תקינים. בדקו את השדות ונסו שוב."
        : typeof body.detail === "string" ? body.detail : "הפעולה נכשלה",
    );
    error.status = response.status;
    if (response.status === 401 && !["/api/auth/login", "/api/auth/register", "/api/auth/me"].includes(url)) {
      showSignIn("ההתחברות פגה. התחברו שוב כדי להמשיך.");
    }
    throw error;
  }
  return response.status === 204 ? null : response.json();
}

function escapeHtml(value) {
  const node = document.createElement("div");
  node.textContent = value;
  return node.innerHTML;
}

async function loadTasks() {
  messageElement.textContent = "טוען משימות…";
  try {
    const tasks = await request("/api/tasks");
    currentTasks = tasks;

    counterElement.textContent =
      `${tasks.filter((task) => task.status === "open").length} פתוחות`;

    tasksElement.innerHTML = tasks.length
      ? tasks
          .map(
            (task) => `
              <article class="task ${task.status === "done" ? "done" : ""}">
                <button
                  class="check"
                  data-action="toggle"
                  data-id="${task.id}"
                  data-status="${task.status}"
                  aria-label="שינוי סטטוס"
                >
                  ${task.status === "done" ? "✓" : ""}
                </button>

                <div>
                  <h3>${escapeHtml(task.title)}</h3>
                  <p>
                    ${escapeHtml(task.assignee?.name ?? "ללא אחראי")}
                    · ${labels[task.frequency]}
                    ${task.due_date ? ` · ${task.due_date}` : ""}
                  </p>
                </div>

                <button
                  class="edit"
                  data-action="edit"
                  data-id="${task.id}"
                >
                  עריכה
                </button>

                <button
                  class="delete"
                  data-action="delete"
                  data-id="${task.id}"
                >
                  מחיקה
                </button>
              </article>
            `,
          )
          .join("")
      : "<p class='empty'>אין עדיין משימות. זה זמן טוב להתחיל.</p>";

    messageElement.textContent = "";
  } catch (error) {
    messageElement.textContent = error.message;
  }
}

function resetForm() {
  editingTaskId = null;
  assignee.querySelector("option[data-inactive]")?.remove();
  formElement.reset();
  formTitleElement.textContent = "משימה חדשה";
  submitButtonElement.textContent = "הוספת משימה";
  cancelEditElement.hidden = true;
}

function startEditing(task) {
  editingTaskId = task.id;
  document.querySelector("#title").value = task.title;
  document.querySelector("#due-date").value = task.due_date || "";
  document.querySelector("#frequency").value = task.frequency;
  selectTaskAssignee(task);
  formTitleElement.textContent = "עריכת משימה";
  submitButtonElement.textContent = "שמירת שינויים";
  cancelEditElement.hidden = false;
  formElement.scrollIntoView({ behavior: "smooth", block: "center" });
  document.querySelector("#title").focus();
}

function selectTaskAssignee(task) {
  assignee.querySelector("option[data-inactive]")?.remove();
  const value = String(task?.assignee_id ?? "");
  if (value && !Array.from(assignee.options).some((option) => option.value === value)) {
    const option = new Option(task.assignee?.name ?? "אחראי לא פעיל", value);
    option.dataset.inactive = "";
    option.disabled = true;
    assignee.add(option);
  }
  assignee.value = value;
}

async function updateTask(id, changes) {
  await request(`/api/tasks/${id}`, {
    method: "PATCH",
    body: JSON.stringify(changes),
  });

  await loadTasks();
}

async function deleteTask(id) {
  await request(`/api/tasks/${id}`, {
    method: "DELETE",
  });

  await loadTasks();
}

formElement.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {
    title: document.querySelector("#title").value,
    due_date: document.querySelector("#due-date").value || null,
    frequency: document.querySelector("#frequency").value,
  };
  if (!assignee.disabled && !assignee.selectedOptions[0]?.disabled) {
    payload.assignee_id = assignee.value ? Number(assignee.value) : null;
  }
  try {
    if (editingTaskId === null) {
      await request("/api/tasks", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      await loadTasks();
    } else {
      await updateTask(editingTaskId, payload);
    }
    resetForm();
  } catch (error) {
    messageElement.textContent = error.message;
  }
});

cancelEditElement.addEventListener("click", resetForm);

tasksElement.addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-action]");

  if (!button) {
    return;
  }

  const action = button.dataset.action;
  const id = button.dataset.id;

  try {
    if (action === "toggle") {
      const status =
        button.dataset.status === "done" ? "open" : "done";

      await updateTask(id, { status });
    }

    if (action === "delete") {
      await deleteTask(id);
      if (Number(id) === editingTaskId) {
        resetForm();
      }
    }

    if (action === "edit") {
      const task = currentTasks.find((item) => item.id === Number(id));
      if (task) {
        startEditing(task);
      }
    }
  } catch (error) {
    messageElement.textContent = error.message;
  }
});

function setAuthMode(value) {
  registering = value;
  document.querySelector("#auth-title").textContent = value ? "הרשמה" : "התחברות";
  authSubmit.textContent = value ? "הרשמה" : "התחברות";
  authSwitch.textContent = value ? "חזרה להתחברות" : "מעבר להרשמה";
  for (const input of [authName, authConfirm]) {
    input.closest("label").hidden = !value;
    input.disabled = !value;
    input.required = value;
  }
  authPassword.minLength = value ? 15 : 1;
  authPassword.autocomplete = value ? "new-password" : "current-password";
  authPassword.value = "";
  authConfirm.value = "";
}

function showSignIn(message = "") {
  workspace.hidden = true;
  currentTasks = [];
  tasksElement.replaceChildren();
  counterElement.textContent = "";
  resetForm();
  assignee.replaceChildren(new Option("ללא אחראי", ""));
  assignee.disabled = true;
  authPanel.hidden = false;
  setAuthMode(false);
  authStatus.textContent = message;
  authEmail.focus();
}

async function showWorkspace(user) {
  authForm.reset();
  authPanel.hidden = true;
  workspace.hidden = false;
  document.querySelector("#account-name").textContent = user.name;
  authStatus.textContent = "";
  await Promise.all([
    loadTasks(),
    request("/api/users").then((users) => {
      if (workspace.hidden) return;
      assignee.replaceChildren(new Option("ללא אחראי", ""));
      for (const user of users) assignee.add(new Option(user.name, String(user.id)));
      selectTaskAssignee(currentTasks.find((task) => task.id === editingTaskId));
      assignee.disabled = false;
    }).catch((error) => {
      if (!workspace.hidden) authStatus.textContent = `טעינת האחראים נכשלה: ${error.message}`;
    }),
  ]);
}

authSwitch.addEventListener("click", () => {
  setAuthMode(!registering);
  authStatus.textContent = "";
  (registering ? authName : authEmail).focus();
});

authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (registering && authPassword.value !== authConfirm.value) {
    authStatus.textContent = "הסיסמאות אינן תואמות.";
    authConfirm.focus();
    return;
  }
  const payload = { email: authEmail.value, password: authPassword.value };
  if (registering) payload.name = authName.value;
  authSubmit.disabled = true;
  authSwitch.disabled = true;
  authStatus.textContent = registering ? "נרשם…" : "מתחבר…";
  try {
    const user = await request(registering ? "/api/auth/register" : "/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    await showWorkspace(user);
  } catch (error) {
    authStatus.textContent = error.message;
  } finally {
    authSubmit.disabled = false;
    authSwitch.disabled = false;
  }
});

logoutButton.addEventListener("click", async () => {
  logoutButton.disabled = true;
  try {
    await request("/api/auth/logout", { method: "POST" });
    showSignIn("התנתקת בהצלחה.");
  } catch (error) {
    if (!workspace.hidden) authStatus.textContent = error.message;
  } finally {
    logoutButton.disabled = false;
  }
});

setAuthMode(false);
request("/api/auth/me")
  .then(showWorkspace)
  .catch((error) => showSignIn(error.status === 401 ? "" : error.message));

