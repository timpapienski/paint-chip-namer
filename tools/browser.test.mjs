import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync } from "node:fs";
import { mkdtemp, readFile, realpath, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";
import test from "node:test";
import { setTimeout as delay } from "node:timers/promises";
import { vocabularyBundleVersion } from "../naming.mjs";
import { createTraceGenerator } from "./trace-name.mjs";

const dimensions = ["traditional", "grunge", "goth", "oxytocin", "steam-punk"];
const labels = ["Traditional", "Grunge", "Goth", "Oxytocin", "Steam Punk"];
const bankPath = `/vocabulary/runtime/${vocabularyBundleVersion}/`;
const chrome = process.env.PAINT_FICTION_CHROMIUM ?? [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
].find(existsSync);

async function until(read, accept, description) {
  const deadline = Date.now() + 10_000;
  do {
    const value = await read();
    if (accept(value)) return value;
    await delay(25);
  } while (Date.now() < deadline);
  assert.fail(`Timed out waiting for ${description}`);
}

async function connectProfile(profile) {
  const port = await until(async () => {
    try {
      return (await readFile(join(profile, "DevToolsActivePort"), "utf8")).split("\n")[0].trim();
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
  }, Boolean, "Chromium DevTools");
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const socket = new WebSocket(targets.find(target => target.type === "page").webSocketDebuggerUrl);
  await once(socket, "open");
  return socket;
}

function connectPage(socket) {
  const pending = new Map();
  const requests = [];
  const exceptions = [];
  let nextId = 0;
  socket.addEventListener("message", event => {
    const { id, result, error, method, params } = JSON.parse(event.data);
    if (method === "Network.requestWillBeSent") requests.push(params.request.url);
    if (method === "Runtime.exceptionThrown") exceptions.push(params.exceptionDetails);
    if (!pending.has(id)) return;
    const { resolve, reject } = pending.get(id);
    pending.delete(id);
    if (error) reject(new Error(error.message));
    else resolve(result);
  });
  socket.addEventListener("close", () => {
    for (const { reject } of pending.values()) reject(new Error("Chromium DevTools disconnected"));
    pending.clear();
  });

  function send(method, params = {}) {
    return new Promise((resolve, reject) => {
      const id = ++nextId;
      pending.set(id, { resolve, reject });
      socket.send(JSON.stringify({ id, method, params }));
    });
  }

  async function evaluate(expression) {
    const { result, exceptionDetails } = await send("Runtime.evaluate", { expression, returnByValue: true });
    assert(!exceptionDetails, exceptionDetails?.exception?.description ?? exceptionDetails?.text);
    return result.value;
  }

  return { send, evaluate, requests, exceptions };
}

test("static release updates accessible names at desktop and mobile viewports", { timeout: 60_000 }, async t => {
  assert(chrome, "Set PAINT_FICTION_CHROMIUM to an installed Chromium executable");
  const paths = new Map([
    ["/", ["index.html", "text/html"]],
    ["/style.css", ["style.css", "text/css"]],
    ["/script.js", ["script.js", "text/javascript"]],
    ["/naming.mjs", ["naming.mjs", "text/javascript"]],
    ...[...dimensions, "shared"].map(bank => [`${bankPath}${bank}.json`, [`.${bankPath}${bank}.json`, "application/json"]]),
  ]);
  let allowExperimental = false;
  let delayedBank;
  const server = createServer(async (request, response) => {
    const asset = paths.get(request.url);
    if (!asset || (!allowExperimental && request.url.startsWith(bankPath) && request.url !== `${bankPath}traditional.json`)) {
      response.writeHead(request.url === "/favicon.ico" ? 204 : 404).end();
      return;
    }
    const [path, type] = asset;
    const body = await readFile(new URL(`../${path}`, import.meta.url));
    if (request.url === `${bankPath}goth.json` && delayedBank) await delayedBank;
    response.writeHead(200, { "Content-Type": type, "Cache-Control": "no-store" }).end(body);
  });
  const temp = await realpath(tmpdir());
  const profile = await mkdtemp(join(temp, "paint-fiction-chromium-"));
  t.after(async () => {
    assert.equal(dirname(profile), temp);
    assert(basename(profile).startsWith("paint-fiction-chromium-"));
    await rm(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
  });

  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  t.after(() => {
    server.closeAllConnections();
    return new Promise(resolve => server.close(resolve));
  });
  const origin = `http://127.0.0.1:${server.address().port}`;

  const child = spawn(chrome, [
    "--headless=new", "--disable-background-networking", "--no-first-run",
    "--remote-debugging-port=0", `--user-data-dir=${profile}`, "about:blank",
  ], { stdio: ["ignore", "ignore", "pipe"], windowsHide: true });
  let browserLog = "";
  child.stderr.on("data", chunk => { browserLog = (browserLog + chunk).slice(-4000); });
  const childClosed = new Promise(resolve => child.once("close", resolve));
  let socket;
  try {
    try {
      socket = await Promise.race([connectProfile(profile), once(child, "error").then(([error]) => { throw error; })]);
    } catch (error) {
      throw new Error(`${error.message}\n${browserLog}`, { cause: error });
    }

    const { send, evaluate, requests, exceptions } = connectPage(socket);
    await send("Page.enable");
    await send("Runtime.enable");
    await send("Network.enable");
    const version = await send("Browser.getVersion");
    const namers = Object.fromEntries(await Promise.all(dimensions.map(async id => [id, await createTraceGenerator(id)])));

    async function expectName(color, dimension) {
      const { name } = namers[dimension]({ color });
      await until(() => evaluate(`(() => {
        const result = document.querySelector('#resultName');
        return result && !result.hasAttribute('aria-busy') ? result.textContent : null;
      })()`), actual => actual === name, `${dimension} ${color} to display ${name}`);
      const selection = await evaluate(`({
        hex: document.querySelector('#hexValue').value,
        swatch: getComputedStyle(document.documentElement).getPropertyValue('--selected-color').trim(),
        dimension: document.querySelector('#dimensionPicker').value,
      })`);
      assert.deepEqual(selection, { hex: color, swatch: color, dimension });
    }

    async function setInput(id, value, event) {
      await evaluate(`(() => {
        const input = document.getElementById(${JSON.stringify(id)});
        input.value = ${JSON.stringify(value)};
        input.dispatchEvent(new Event(${JSON.stringify(event)}, { bubbles: true }));
      })()`);
    }

    async function checkLayout(width, height, mobile) {
      const layout = await evaluate(`(() => {
        const rect = selector => document.querySelector(selector).getBoundingClientRect().toJSON();
        const result = document.querySelector('#resultName');
        const range = document.createRange();
        range.selectNodeContents(result);
        const text = range.getBoundingClientRect();
        const footer = rect('.chip-footer');
        return {
          viewport: [innerWidth, innerHeight],
          document: [document.documentElement.scrollWidth, document.documentElement.scrollHeight],
          controls: rect('.tool-panel'), swatch: rect('#paintSwatch'), chip: rect('.chip-panel'),
          picker: rect('#dimensionPicker'), result: rect('#resultName'),
          textFits: text.top >= footer.top && text.bottom <= footer.bottom && text.left >= footer.left && text.right <= footer.right,
        };
      })()`);
      assert.deepEqual(layout.viewport, [width, height]);
      assert.deepEqual(layout.document, layout.viewport, "The release should fit without page scrolling");
      assert(layout.chip.bottom <= height && layout.result.bottom <= layout.chip.bottom);
      assert(layout.textFits && layout.picker.height >= 44, JSON.stringify(layout));
      if (mobile) {
        assert(layout.controls.bottom < layout.chip.top);
        assert(layout.swatch.height >= 56);
      } else {
        assert(layout.controls.right < layout.chip.left);
      }
    }

    for (const [width, height, mobile] of [[1280, 800, false], [390, 844, true], [320, 568, true]]) {
      await send("Emulation.setDeviceMetricsOverride", { width, height, mobile, deviceScaleFactor: 1 });
      await send("Emulation.setTouchEmulationEnabled", { enabled: mobile });
      allowExperimental = false;
      const requestStart = requests.length;
      await send("Page.navigate", { url: origin });
      await expectName("#FFAD42", "traditional");
      const initialBanks = requests.slice(requestStart).filter(url => url.includes(bankPath));
      assert.deepEqual(initialBanks, [`${origin}${bankPath}traditional.json`]);
      allowExperimental = true;

      const markup = await evaluate(`(() => {
        const picker = document.querySelector('#dimensionPicker');
        const result = document.querySelector('#resultName');
        const panel = document.querySelector('.tool-panel');
        const heading = document.querySelector('#page-title');
        const panelGap = parseFloat(getComputedStyle(panel).rowGap);
        const headingBottom = heading.getBoundingClientRect().bottom;
        const pickerTop = document.querySelector('.picker-row').getBoundingClientRect().top;
        return {
          title: document.title,
          heading: heading.textContent,
          compactHeading: panel.firstElementChild === heading && !/color counter/i.test(panel.textContent) &&
            Math.abs(pickerTop - headingBottom - panelGap) < 1,
          ids: Array.from(picker.options, option => option.value),
          labels: Array.from(picker.options, option => option.textContent),
          pickerLabel: picker.labels[0].textContent,
          colorLabel: document.querySelector('#colorPicker').labels[0].textContent,
          live: result.getAttribute('aria-live'),
          resultCount: document.querySelectorAll('.result-name').length,
          oldButton: !!document.querySelector('#nameButton'),
          diagnosticGlobal: typeof window.paintChipNamer,
        };
      })()`);
      assert.deepEqual(markup, {
        title: "Paint Fiction", heading: "Paint Fiction", compactHeading: true,
        ids: dimensions, labels, pickerLabel: "Dimension", colorLabel: "Color", live: "polite",
        resultCount: 1, oldButton: false, diagnosticGlobal: "undefined",
      });
      await checkLayout(width, height, mobile);

      if (!mobile) {
        await evaluate("document.querySelector('#dimensionPicker').focus()");
        const arrow = { key: "ArrowDown", code: "ArrowDown", windowsVirtualKeyCode: 40 };
        await send("Input.dispatchKeyEvent", { type: "keyDown", ...arrow });
        await send("Input.dispatchKeyEvent", { type: "keyUp", ...arrow });
        await expectName("#FFAD42", "grunge");
      }

      // A late experimental bank must never overwrite a newer color/dimension selection.
      let releaseBank;
      delayedBank = new Promise(resolve => { releaseBank = resolve; });
      try {
        await setInput("dimensionPicker", "goth", "change");
        await until(() => evaluate("document.querySelector('#resultName').getAttribute('aria-busy')"), value => value === "true", "pending Goth result");
        await setInput("dimensionPicker", "traditional", "change");
        await setInput("colorPicker", "#808080", "input");
        await expectName("#808080", "traditional");
      } finally {
        releaseBank();
        delayedBank = undefined;
      }

      for (const dimension of dimensions.slice(1)) {
        await setInput("dimensionPicker", dimension, "change");
        await expectName("#808080", dimension);
        await setInput("colorPicker", "#2e86ab", "change");
        await expectName("#2E86AB", dimension);
        await checkLayout(width, height, mobile);
        await setInput("colorPicker", "#808080", "input");
        await expectName("#808080", dimension);
      }
      await setInput("dimensionPicker", "grunge", "change");
      await setInput("colorPicker", "#f5d1e0", "input");
      await expectName("#F5D1E0", "grunge");
      await checkLayout(width, height, mobile);

      if (process.env.PAINT_FICTION_SCREENSHOTS) {
        const { data } = await send("Page.captureScreenshot", { format: "png" });
        const path = join(process.env.PAINT_FICTION_SCREENSHOTS, `paint-fiction-${width}x${height}.png`);
        await writeFile(path, Buffer.from(data, "base64"));
      }
      t.diagnostic(`${version.product}: ${width}×${height} ${mobile ? "mobile" : "desktop"} passed`);
    }
    assert(requests.every(url => new URL(url).origin === origin), "Browser made an off-origin request");
    assert.deepEqual(exceptions, []);
  } catch (error) {
    if (error.message === "Chromium DevTools disconnected") {
      throw new Error(`${error.message}\n${browserLog}`, { cause: error });
    }
    throw error;
  } finally {
    socket?.close();
    if (child.exitCode === null) child.kill();
    await childClosed;
  }
});
