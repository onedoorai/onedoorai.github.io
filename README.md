# onedoorai.github.io

The documentation site of [OneDoorAI](https://github.com/fluxorsoft/onedoorai), a governed LLM gateway and eval gate, built
on LiteLLM and Inspect, that runs anywhere. Built with MkDocs and Material for MkDocs.

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
mkdocs serve -a 127.0.0.1:8770      # preview
mkdocs build --strict               # the site, in site/
```

`.github/workflows/pages.yml` builds with `mkdocs build --strict` and publishes to GitHub Pages on every push to main.
Content describes the released OneDoorAI 1.1.5 only.

The demo dashboard at `/demo/` (made-up data, static) is built from a released tag with `scripts/build_demo.py`; see
the script's first lines for the steps. Rebuild it at each release. Fonts: [docs/assets/fonts/OFL.txt](docs/assets/fonts/OFL.txt).
