# onedoorai.github.io

The documentation site of [OneDoorAI](https://github.com/fluxorsoft/onedoorai), built with MkDocs and Material for MkDocs.

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # Windows: .venv\Scripts\pip
mkdocs serve -a 127.0.0.1:8770      # preview
mkdocs build --strict               # the site, in site/
```

`.github/workflows/pages.yml` builds with `mkdocs build --strict` and publishes to GitHub Pages on every push to main.
Content describes the released OneDoorAI 1.1.4 only. Fonts: [docs/assets/fonts/OFL.txt](docs/assets/fonts/OFL.txt).
