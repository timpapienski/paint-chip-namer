# Paint Fiction

Paint Fiction explores how color and language can evoke memory and imagination through deterministic paint naming.

## v1.1

Serve the repository root over HTTP and open `index.html`. Any static file server that serves JavaScript modules and JSON works. For example, with Python installed, run `python -m http.server 8000 --bind 127.0.0.1` and open `http://127.0.0.1:8000/`.

Choose a color and a dimension. The name updates as either selection changes. Traditional is the default, followed by Grunge, Goth, Oxytocin, and Steam Punk. The browser uses the frozen vocabulary served with the app and generates names locally.

See the [acceptance methodology and results](docs/acceptance.md) for the exhaustive RGB comparison, experimental generator diagnostics, and browser checks.

## v1.0.0 baseline

Open `index.html` in a browser, choose a color, and select **Name the Color**. The baseline retains the original Paint Chip Namer title and interaction. It runs locally without a build step, external requests, or additional dependencies.

The three runtime files were extracted byte for byte from `codex-sandbox` commit `bc8fa4672c037da7a34655e31bde908b8abb9da4`, historically labeled “v2.0 mobile responsive, moved to S3 on AWS”. This is the first standalone release of the recovered application.

The original application code is available under the [MIT License](LICENSE).
