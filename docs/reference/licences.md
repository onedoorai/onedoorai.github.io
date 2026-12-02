---
title: "Licences"
description: "OneDoorAI's licence, LiteLLM's, Inspect's, the runner's Terraform, and the fonts of this site."
---

# Licences

- **OneDoorAI** is [Apache-2.0](https://github.com/fluxorsoft/onedoorai/blob/v1.1.3/LICENSE), made by
  [Fluxor Software](https://getpipewright.dev/).
- **LiteLLM** is MIT, except its `enterprise` folder, whose licence does not allow production use or distribution
  without an agreement with BerriAI. OneDoorAI does not use it, so
  [the gateway image](https://github.com/fluxorsoft/onedoorai/blob/v1.1.3/gateways/litellm/gateway/Dockerfile) leaves it
  out.
- **Inspect** (`inspect_ai`) is MIT, from the [UK AI Security Institute](https://inspect.aisi.org.uk/). OneDoorAI's
  governed evaluation runs Inspect's own tasks and scorers through the door, and installs it with
  `pip install "onedoorai[inspect]"`; tasks from Inspect Evals (`inspect_evals`, MIT) can be used in suites.
- **The runner image** includes Terraform (Business Source License 1.1).
- **This site** is built with [MkDocs](https://www.mkdocs.org/) and [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/)
  (MIT). Its fonts, Space Grotesk and JetBrains Mono, are served from the site itself under the
  [SIL Open Font License 1.1](../assets/fonts/OFL.txt).

## Names

"LiteLLM" is BerriAI's name, used here to say what OneDoorAI runs. Google Cloud, Cloud Run, Gemini, Vertex AI and Model
Armor are Google's names. Inspect is a project of the UK AI Security Institute. OneDoorAI is not affiliated with BerriAI,
Google or the UK AI Security Institute.
