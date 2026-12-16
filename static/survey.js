const slug = window.location.pathname.split("/").filter(Boolean).pop();
const title = document.getElementById("title");
const description = document.getElementById("description");
const form = document.getElementById("survey-form");
const blocksContainer = document.getElementById("blocks");
const message = document.getElementById("message");

let survey = null;

function showMessage(text, isError = false) {
  message.textContent = text;
  message.className = isError ? "message error" : "message success";
}

function renderSurvey(data) {
  title.textContent = data.title;
  description.textContent = data.description || "";
  blocksContainer.replaceChildren();

  data.blocks.forEach((block, index) => {
    const fieldset = document.createElement("fieldset");
    const legend = document.createElement("legend");
    legend.textContent = `${index + 1}. ${block.text}`;
    fieldset.appendChild(legend);

    block.options.forEach((option) => {
      const label = document.createElement("label");
      label.className = "option";

      const input = document.createElement("input");
      input.type = block.type === "single_choice" ? "radio" : "checkbox";
      input.name = block.id;
      input.value = option.id;

      label.appendChild(input);
      label.appendChild(document.createTextNode(` ${option.text}`));
      fieldset.appendChild(label);
    });

    blocksContainer.appendChild(fieldset);
  });
}

async function loadSurvey() {
  try {
    const response = await fetch(`/api/surveys/${encodeURIComponent(slug)}`);
    if (!response.ok) {
      throw new Error("Опрос не найден");
    }
    survey = await response.json();
    renderSurvey(survey);
  } catch (error) {
    form.hidden = true;
    showMessage(error.message, true);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!survey) {
    return;
  }

  const answers = {};

  for (const block of survey.blocks) {
    const selected = Array.from(form.elements)
      .filter((element) => element.name === block.id && element.checked)
      .map((element) => element.value);

    if (selected.length === 0) {
      showMessage(`Ответьте на вопрос: ${block.text}`, true);
      return;
    }

    answers[block.id] = selected;
  }

  try {
    const response = await fetch(
      `/api/surveys/${encodeURIComponent(slug)}/responses`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers }),
      },
    );

    if (!response.ok) {
      const data = await response.json();
      throw new Error(
        typeof data.detail === "string" ? data.detail : "Не удалось сохранить ответы",
      );
    }

    const data = await response.json();
    form.hidden = true;
    showMessage(`Спасибо! Ответы сохранены. Номер: ${data.submission_id}`);
  } catch (error) {
    showMessage(error.message, true);
  }
});

document.addEventListener("DOMContentLoaded", loadSurvey);
