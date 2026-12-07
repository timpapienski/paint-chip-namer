# Paint Fiction

**Every color is a story you already know.**

A deterministic color-naming experiment in constrained serendipity.

Choose a color and one of five creative dimensions. Traditional is the default, followed by Grunge, Goth, Oxytocin, and Steam Punk. The name updates as either selection changes. Paint Fiction generates names in the browser with the frozen vocabulary shipped alongside the app. [Try the production demo](https://paint-chip-namer-tim.s3.us-west-2.amazonaws.com/index.html)

## Project history

- The original **two-hour proof of concept** explored deterministic paint naming. The `v1.0.0` tag preserves the standalone Paint Chip Namer baseline.
- **Product discovery and vocabulary preparation** defined the five dimensions and the naming rules, then sourced, reviewed, converted, and froze the vocabulary. [Acquisition and vocabulary records](vocabulary/README.md)
- The subsequent **v1.1 engineering sprint** implemented and verified the accepted design in **11 minutes 58 seconds**. Traditional matched all **16,777,216** baseline RGB results. The cosmetic corrections and production release followed the sprint. [Engineering acceptance](docs/acceptance.md) · [Post-sprint corrections](docs/v1.1-post-sprint-cosmetics.md) · [v1.1.0 release](docs/releases/v1.1.0.md)

## Run locally

Serve the repository root over HTTP with a static file server that serves JavaScript modules and JSON. With Python available, run this command from the repository root.

```text
python -m http.server 8000 --bind 127.0.0.1
```

Open the local app in your browser. [Local app](http://127.0.0.1:8000/)

## Licensing

The original application code is MIT-licensed. The vocabulary includes separately attributed data from Open English WordNet, Princeton WordNet, and the Carnegie Mellon Pronouncing Dictionary. [MIT application license](LICENSE) · [Vocabulary source notices](vocabulary/runtime/v1.1-vocabulary-1/notices.json)
