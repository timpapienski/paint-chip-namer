import { createExperimentalNamer, createTraditionalNamer, vocabularyDirectory } from "./naming.mjs";

const vocabularyRequests = new Map();
const namers = new Map();

function loadVocabulary(bank) {
  if (!vocabularyRequests.has(bank)) {
    const url = new URL(`${bank}.json`, vocabularyDirectory);
    const request = fetch(url).then(response => {
      if (!response.ok) throw new Error(`Unable to load ${bank} vocabulary (HTTP ${response.status})`);
      return response.json();
    }).catch(error => {
      vocabularyRequests.delete(bank);
      throw error;
    });
    vocabularyRequests.set(bank, request);
  }
  return vocabularyRequests.get(bank);
}

function loadNamer(dimension) {
  if (!namers.has(dimension)) {
    const bank = loadVocabulary(dimension);
    const request = dimension === "traditional"
      ? bank.then(createTraditionalNamer)
      : Promise.all([bank, loadVocabulary("shared")]).then(([dimensional, shared]) => {
        const generate = createExperimentalNamer(dimensional, shared);
        return hex => generate(hex).name;
      });
    namers.set(dimension, request.catch(error => {
      namers.delete(dimension);
      throw error;
    }));
  }
  return namers.get(dimension);
}

const colorPicker = document.querySelector("#colorPicker");
const dimensionPicker = document.querySelector("#dimensionPicker");
const hexValue = document.querySelector("#hexValue");
const resultName = document.querySelector("#resultName");
let updateId = 0;

async function updateName() {
  const id = ++updateId;
  const color = colorPicker.value.toUpperCase();
  const dimension = dimensionPicker.value;
  document.documentElement.style.setProperty("--selected-color", color);
  hexValue.value = color;
  resultName.setAttribute("aria-busy", "true");

  let name;
  try {
    const generate = await loadNamer(dimension);
    if (id !== updateId) return;
    name = generate(color);
  } catch {
    if (id !== updateId) return;
    name = "Unable to load a name.";
  }

  if (resultName.textContent !== name) resultName.textContent = name;
  resultName.removeAttribute("aria-busy");
}

colorPicker.addEventListener("input", updateName);
colorPicker.addEventListener("change", updateName);
dimensionPicker.addEventListener("change", updateName);
updateName();