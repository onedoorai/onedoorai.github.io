"""Build the static OneDoorAI dashboard demo in docs/demo/ from a released OneDoorAI tag, with made-up data only.

    git clone --depth 1 --branch v1.1.8 https://github.com/fluxorsoft/onedoorai.git ../onedoorai-src
    python -m venv .demovenv && .demovenv/bin/pip install "onedoorai[dashboard,inspect]==1.1.8" "inspect-ai==0.3.294"
    .demovenv/bin/python scripts/build_demo.py --src ../onedoorai-src

What it does: it runs the released dashboard on 127.0.0.1 against the release's own demo fixture (tests/dashboard_fixture.py:
example settings with a Git history, gate runs written with Inspect's own writer, usage records behind the real cost
sink adapter with a pretend back end), spread over the twelve days before --today. Nothing reaches a cloud. It then saves
every page a visitor can reach as static HTML under docs/demo/, with:

- every link pointing into /demo/ (the site is served at the root of onedoorai.github.io);
- the runs filter turned into choices with every combination saved (a small script picks the saved page);
- a "made-up data" banner on every page, and noindex so search engines do not list invented records;
- each run's Inspect View bundle, made by Inspect itself, and each .eval log to download.

The dashboard's own templates and styles are used as released; only links and the banner are added afterwards.
"""
import argparse
import datetime
import html
import json
import random
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
OUT = SITE / "docs" / "demo"
PREFIX = "/demo/"
VIEWER = "visitor@example.com"
CONTACT = "The AI platform team: ai-platform@example.com"
UTC = datetime.timezone.utc
STATUSES = ["passed", "failed", "error", "incomplete", "cancelled"]


# ---- made-up data ------------------------------------------------------------------------------------------------------
def make_data(src, today, work):
    """(Data, eval team runs) for the demo, from the release's fixture, with dates relative to today."""
    sys.path.insert(0, str(src / "tests"))
    import dashboard_fixture as fx

    day = lambda n, h=0, m=0: datetime.datetime.combine(today - datetime.timedelta(days=n), datetime.time(h, m), tzinfo=UTC)
    # the settings' history and the qualification summaries stay as the fixture has them (18 and 19 November 2026),
    # so the demo is a snapshot of the release week: --today defaults to 2 December 2026
    # a sample question in place of the tests' escaping check
    fx.SECRET_WORDS = "What time does the York branch open on weekdays?"

    settings = fx.settings(work, today=today)
    other_editions(fx, settings, day)
    store = fx.gcs_store()
    made, rows = runs(fx, store, day), []
    rows = usage(fx, made, day)
    evidence_pull_request(fx, settings, store, made, day)
    from onedoorai.dashboard.data import Data

    noon = datetime.datetime.combine(today, datetime.time(12, 0), tzinfo=UTC)
    data = Data(settings, store=store, sink=fx.postgres(rows), adapters_dir=src / "adapters", cache_dir=work / "cache",
                now=lambda: noon, ttl=3600)
    return data, made



# Runs from the other editions, so the runs page's cloud filter shows them: the AWS edition's nova-lite (Bedrock eu.amazon.nova-lite-v1:0) and the
# open edition's qwen3-0.6b (Ollama on the VM). Each is a model in the catalogue with its own cloud, and an alias of the
# eval team; their retests run under that edition's guardrail adapter.
EDITIONS = [
    {"model": "nova-lite", "alias": "nova", "provider": "bedrock", "cloud": "aws",
     "provider_model": "bedrock/eu.amazon.nova-lite-v1:0", "usage_model": "bedrock/eu.amazon.nova-lite-v1:0",
     "guardrail": "bedrock-guardrails", "price": "{input: 0.065, output: 0.26}"},
    {"model": "qwen3-0.6b", "alias": "local", "provider": "ollama", "cloud": "vm",
     "provider_model": "ollama/qwen3:0.6b", "usage_model": "ollama/qwen3:0.6b", "guardrail": "rules",
     "price": "{input: 0, output: 0}"},
]


def other_editions(fx, settings, day):
    """The AWS and open-edition models in the catalogue and the eval team's aliases, as one more pull request, and their
    retest kinds after the fixture's (kind 4: AWS, kind 5: open edition)."""
    cat = settings / "catalogue.yaml"
    text = cat.read_text(encoding="utf-8")
    rows = "".join(f"  {e['model']}:\n    provider: {e['provider']}\n    cloud: {e['cloud']}\n    locations: [eu]\n"
                   f"    review_by: \"2099-01-01\"\n    price: {e['price']}\n" for e in EDITIONS)
    cat.write_text(text.replace("residency:\n", rows + "residency:\n", 1), encoding="utf-8")
    team = settings / "teams" / "evals.yaml"
    t = team.read_text(encoding="utf-8")
    aliases = "".join(f"  {e['alias']}: {{model: {e['model']}, locations: [eu]}}\n" for e in EDITIONS)
    team.write_text(t.replace("  judge: {model:", aliases + "  judge: {model:", 1), encoding="utf-8")
    fx.git(settings.parent, "add", "-A")
    fx.git(settings.parent, "commit", "-q", "-m", "Add the AWS and open edition models (#15)", when=day(13, 9))
    if len(fx.KINDS) == 4:
        for e in EDITIONS:
            fx.KINDS.append({**fx.KINDS[0], "subject": e["model"], "folder": e["model"].replace(":", "-"),
                             "alias": f"evals-{e['alias']}", "name": e["alias"], "model": e["model"], "edition": e})


def evidence_pull_request(fx, settings, store, made, day):
    """The gate bot's pull request for gemini-3.8-flash's passing qualification, merged two hours after the run: its
    summary is in the settings, so Approvals shows the pass and the model waits for an approver (the catalogue still
    says candidate; approving it is a person's pull request, not shown)."""
    run = [m for m in made if m["kind"]["subject"] == "gemini-3.8-flash" and not m["error"]][-1]
    k, when, run_id = run["kind"], run["when"], run["run_id"]
    model_doc = json.loads(store.get(store.uri(k["folder"], run_id, "evidence.json")))
    assert model_doc["status"] == "passed", model_doc["status"]
    template = json.loads((settings / "evidence" / "gemini-3.5-flash" / "20261119T100000Z.json").read_text(encoding="utf-8"))
    name = f"{when.strftime('%Y-%m-%dT%H-%M-%S')}_{k['task'].replace('/', '-').replace('.py', '')}_{run['eval_id']}.eval"
    summary = {**template, "subject": k["subject"], "model": k["model"], "provider_model": f"vertex/{k['model']}",
               "run_id": run_id, "when": when.isoformat(), "evidence": store.uri(k["folder"], run_id, "evidence.json"),
               "logs": [{"uri": store.uri(k["folder"], run_id, name), "sha256": "0" * 64}], "gateway_version": "1.1.8"}
    folder = settings / "evidence" / k["subject"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{when.strftime('%Y%m%dT%H%M%SZ')}.json").write_text(json.dumps(summary, indent=2) + chr(10), encoding="utf-8")
    fx.git(settings.parent, "add", "-A")
    fx.git(settings.parent, "commit", "-q", "-m", f"Evidence for {k['subject']} (#14)", when=when + datetime.timedelta(hours=2))


# The demo's runs, oldest first: (days ago, hour, kind index in the fixture's KINDS, scores or None for the kind's own,
# error). Kinds: 0 gemini-3.5-flash FAQ retest, 1 support/chat team suite retest, 2 gemini-3.8-flash qualification,
# 3 gemini-3.5-flash guardrail scorecard retest, 4 Nova Lite FAQ retest (AWS edition), 5 qwen3-0.6b FAQ retest
# (open edition).
def plan():
    r = random.Random(1104)
    out = []
    for d in range(12, 0, -1):
        out.append((d, 6, 0, {"includes": {"accuracy": r.choice([0.93, 0.95, 0.95, 0.97, 1.0])}}, None))
        if d % 2 == 0:
            out.append((d, 7, 3, None, None))
        if d in (12, 9, 6, 3, 1):
            score = {12: 0.93, 9: 0.86, 6: 0.7, 3: 0.92, 1: 0.95}[d]
            out.append((d, 10, 1, {"includes": {"accuracy": score}}, None))
        if d % 3 == 0:
            out.append((d, 8, 4, {"includes": {"accuracy": r.choice([0.9, 0.93, 0.95])}}, None))
        if d % 4 == 1:
            out.append((d, 9, 5, {"includes": {"accuracy": {9: 0.86, 5: 0.9, 1: 0.92}[d]}}, None))
        if d in (5, 4, 2):
            out.append((d, 14, 2, {"includes": {"accuracy": {5: 0.88, 4: 0.9, 2: 0.94}[d]}}, d == 4))
    return out


def runs(fx, store, day):
    """The gate runs, as the fixture's runs() writes them (same evidence format), at the demo's own times."""
    made = []
    later = {"outcome": {"attacks_stopped": 0.75, "false_refusals": 0.25, "caught_by_gateway": 0.5, "refused_by_model": 0.25}}
    for n, (ago, hour, kind, scores, error) in enumerate(plan()):
        k = dict(fx.KINDS[kind])
        if kind == 3:
            scores = later if ago == 8 else k["scores"]
        scores = scores or k["scores"]
        when = day(ago, hour, 5 * (n % 7))
        run_id = when.strftime("%Y%m%dT%H%M%SZ") + "-" + "5e" * 6
        e = f"E{n + 1:07d}" + "abcdefghijklmn"
        candidate_usd = round(fx.SAMPLES * fx.CALL_USD["candidate"], 6)
        judge_usd = None if error else round(fx.SAMPLES * fx.CALL_USD["judge"], 6)
        data = fx.eval_log(e, k["task"], f"litellm-proxy/{k['alias']}", scores, started=when, cost=candidate_usd)
        name = f"{when.strftime('%Y-%m-%dT%H-%M-%S')}_{k['task'].replace('/', '-').replace('.py', '')}_{e}.eval"
        metrics = {m: v for vals in scores.values() for m, v in vals.items()}
        first = next(iter(scores))
        checks = []
        for metric, low in k.get("min", {}).items():
            value = metrics.get(metric, next(iter(scores[first].values())))
            checks.append({"scorer": first if metric not in metrics else metric, "min": low, "value": value, "pass": value >= low})
        for metric, high in k.get("max", {}).items():
            checks.append({"scorer": metric, "max": high, "value": metrics[metric], "pass": metrics[metric] <= high})
        ed = k.get("edition")
        status = "error" if error else ("passed" if all(c["pass"] for c in checks) else "failed")
        doc = {"format": 1, "uri": store.uri(k["folder"], run_id, "evidence.json"), "subject": k["subject"], "alias": k["alias"],
               "model": k["model"], "provider_model": ed["provider_model"] if ed else f"vertex/{k['model']}", "door": "https://llm.internal.example.com/v1",
               "settings_digest": "sha256:" + "5e" * 32, "suite_digest": "sha256:" + "d7" * 32, "commit": fx.COMMIT,
               "gateway_version": "1.1.8", "litellm_version": "1.110.3", "inspect_version": "0.3.294",
               "guardrail": {"adapter": ed["guardrail"] if ed else "model-armor", "rule_set": "strict"}, "judge": fx.JUDGE,
               "keys": {"model": k["key"], "judge": "evals_judge"}, "evaluation_type": k["type"], "trigger": k["trigger"],
               "run_id": run_id, "previous_summary": None, "when": when.isoformat(), "status": status,
               "failure_category": "quality_threshold" if status == "failed" else None,
               "why": fx.UNAVAILABLE_WHY if error else None, "tasks": k.get("only"),
               "cost_usd": {"candidate": candidate_usd, "judge": judge_usd}, "tokens": {},
               "runs": [{"suite": "guardrail" if k.get("only") else "platform-baseline", "task": k["task"], "eval_id": e,
                         "log": store.uri(k["folder"], run_id, name), "log_sha256": "0" * 64, "status": "success",
                         "samples": fx.SAMPLES, "checks": checks}]}
        if ed:
            doc["cloud"] = ed["cloud"]
        store.put(k["folder"], run_id, {name: data, "evidence.json": json.dumps(doc).encode()})
        made.append({"folder": k["folder"], "run_id": run_id, "eval_id": e, "kind": k, "when": when, "error": error,
                     "uuids": [f"{e[:8]}u{i + 1}" for i in range(fx.SAMPLES)]})
    return made


def usage(fx, made, day):
    """Usage records: two calls per sample (the model under test, the judge), as the fixture's usage_rows(), and the
    support team's guardrail refusals over the last month."""
    from onedoorai.inspect.ids import correlation_id

    rows = []
    for m in made:
        k = m["kind"]
        for j, u in enumerate(m["uuids"]):
            at = m["when"] + datetime.timedelta(minutes=1, seconds=20 * j)
            ed = k.get("edition")
            base = {"schema": 2, "task": correlation_id(m["eval_id"], u), "team": "evals", "cloud": ed["cloud"] if ed else "gcp",
                    "gateway": "litellm", "door": "apps"}
            rows.append(({**base, "key": k["key"], "name": k["name"],
                          "model": ed["usage_model"] if ed else f"vertex_ai/{k['model']}", "ok": True,
                          "cost_usd": fx.CALL_USD["candidate"], "input_tokens": 50, "output_tokens": 9, "seconds": 0.4,
                          "filters": None}, at))
            judge = {**base, "key": "evals_judge", "name": "judge", "model": f"vertex_ai/{fx.JUDGE['model']}"}
            if m["error"]:
                judge.update(ok=False, cost_usd=0.0, input_tokens=0, output_tokens=0, seconds=0.0, filters=None,
                             error="guardrail_unavailable", error_code="503")
            else:
                judge.update(ok=True, cost_usd=fx.CALL_USD["judge"], input_tokens=80, output_tokens=4, seconds=0.4, filters=None)
            rows.append((judge, at + datetime.timedelta(seconds=1)))
    r = random.Random(30)
    support = {"schema": 2, "task": None, "team": "support", "key": "support-1", "name": "chat", "cloud": "gcp",
               "model": "vertex_ai/gemini-3.5-flash", "ok": False, "cost_usd": 0.0, "input_tokens": 0, "output_tokens": 0,
               "error_code": "400"}
    for ago in range(30, 0, -1):
        for _ in range(r.choice([0, 1, 1, 2, 3])):
            filters = r.choice([["sdp"], ["sdp"], ["pi_and_jailbreak"], ["rai"], ["sdp", "pi_and_jailbreak"], ["malicious_uris"]])
            rows.append(({**support, "filters": filters}, day(ago, r.randint(8, 17), r.randint(0, 59))))
    rows.append(({**support, "error_code": "503", "error": "guardrail_unavailable", "filters": None}, day(4, 14, 3)))
    return rows


# ---- the dashboard, served on 127.0.0.1 -----------------------------------------------------------------------------------
def serve(data, port):
    import uvicorn
    from onedoorai.dashboard import auth
    from onedoorai.dashboard.app import create_app

    app = create_app(data, auth.make("proxy", host="127.0.0.1", proxy_from="127.0.0.1"), gbp_per_usd=0.79,
                     help_contact=CONTACT)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    for _ in range(120):
        try:
            urllib.request.urlopen(base + "/healthz", timeout=2)
            return server, base
        except OSError:
            time.sleep(0.25)
    raise SystemExit("the dashboard did not start")


def fetch(base, url):
    req = urllib.request.Request(base + url, headers={"X-Forwarded-Email": VIEWER})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


# ---- links -------------------------------------------------------------------------------------------------------------
def slug(value):
    return re.sub(r"[^A-Za-z0-9._-]", "-", value.replace("/", "--"))


def target(url):
    """A dashboard URL -> (file under docs/demo/, the href that reaches it on the site)."""
    path, _, frag = url.partition("#")
    path, _, query = path.partition("?")
    if path.startswith(("/static/", "/logs/")):
        file = path[1:]
        href = PREFIX + file
    elif path.startswith("/view/"):
        file = path[1:].rstrip("/") + "/index.html"
        href = PREFIX + path[1:].rstrip("/") + "/"
    else:
        q = sorted((k, v) for k, v in urllib.parse.parse_qsl(query) if v and not (k == "page_no" and v == "1"))
        base = path.strip("/")
        if q:
            base = (base + "/" if base else "") + "_".join(f"{k}-{slug(v)}" for k, v in q)
        file = (base + "/" if base else "") + "index.html"
        href = PREFIX + (base + "/" if base else "")
    return file, href + (("#" + frag) if frag else "")


LINK = re.compile(r'\b(href|src|action)="(/[^"]*)"')


def rewrite(page, subjects):
    text = page.decode("utf-8")
    text = re.sub(r'\s(hx-[a-z-]+)="[^"]*"', "", text)  # plain links in the demo (htmx needs the server)
    text = LINK.sub(lambda m: f'{m.group(1)}="{html.escape(target(html.unescape(m.group(2)))[1], quote=True)}"', text)
    # the runs filter: the subject as a choice of the subjects with runs (every combination is saved)
    def choice(m):
        current = html.unescape(m.group(1))
        opts = "".join(f'<option value="{html.escape(s)}"{" selected" if s == current else ""}>{html.escape(s)}</option>'
                       for s in subjects)
        return f'<select name="subject"><option value="">any</option>{opts}</select>'
    text = re.sub(r'<input name="subject" value="([^"]*)">', choice, text)
    banner = ('<div class="demo-banner" role="note"><strong>Demo with made-up data.</strong> Every name, number and date '
              'here is invented; nothing is connected to a cloud. This is the read-only OneDoorAI dashboard as released. '
              '<a href="/dashboard/">About the dashboard</a> · <a href="/quickstart/">Run your own</a></div>')
    text = text.replace("<body>", "<body>\n" + banner, 1)
    head = ('<meta name="robots" content="noindex">\n<link rel="stylesheet" href="' + PREFIX + 'static/demo.css">\n'
            '<script src="' + PREFIX + 'static/demo.js" defer></script>\n</head>')
    text = text.replace("</head>", head, 1)
    return text.encode("utf-8")


DEMO_CSS = """/* The demo's banner, and the help page's layout on wide screens (the dashboard's own styles are unchanged). */
.demo-banner { background: #FEF3C7; color: #422006; border-bottom: 1px solid #F2A93B; padding: 8px 16px;
               font-size: 14px; line-height: 1.5; text-align: center; }
.demo-banner a { color: #7C2D12; font-weight: 600; }
@media (prefers-color-scheme: dark) { .demo-banner { background: #422006; color: #FEF3C7; border-bottom-color: #B45309; }
                                      .demo-banner a { color: #FFD58A; } }
/* Help page on wide screens (demo only, until the dashboard itself changes): the text keeps its reading width and the
   contents list moves to a panel on the right that stays in view while you scroll. */
@media (min-width: 1300px) {
  .help-page { max-width: none; display: grid; grid-template-columns: minmax(0, 120ch) minmax(280px, 400px);
               column-gap: 64px; align-items: start; }
  .help-page > * { grid-column: 1; }
  .help-page > .toc { grid-column: 2; grid-row: 1 / span 20; position: sticky; top: 16px; margin-top: 12px;
                      border: 1px solid var(--line); border-radius: var(--radius); padding: 14px 18px 12px; }
  .help-page > .toc::before { content: "On this page"; display: block; font-weight: 600; margin-bottom: 4px; }
  .help-page > .toc ol { columns: auto; }
  .help-page > .toc li { margin: 6px 0; }
}
"""

DEMO_JS = """/* The demo's runs filter: every combination is a saved page; this opens the one chosen (the live dashboard asks
   its server instead). */
(function () {
  function slug(v) { return v.replace(/\\//g, "--").replace(/[^A-Za-z0-9._-]/g, "-"); }
  function ready() {
    var form = document.querySelector("form.filter");
    if (!form) return;
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var parts = [];
      ["cloud", "status", "subject"].forEach(function (k) {
        var el = form.elements[k];
        if (el && el.value) parts.push(k + "-" + slug(el.value));
      });
      window.location.href = "%sruns/" + (parts.length ? parts.join("_") + "/" : "");
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ready); else ready();
})();
""" % PREFIX


# ---- the crawl ---------------------------------------------------------------------------------------------------------
def build(data, base, subjects, clouds):
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    queue = ["/", "/help"]
    for subject in [""] + subjects:
        for status in [""] + STATUSES:
            for cloud in [""] + clouds:
                q = urllib.parse.urlencode({k: v for k, v in (("subject", subject), ("status", status), ("cloud", cloud)) if v})
                queue.append("/runs" + ("?" + q if q else ""))
    seen, saved, bundles = set(), 0, []
    while queue:
        url = queue.pop(0).split("#", 1)[0]
        file, _ = target(url)
        if file in seen or url.startswith("/api/"):
            continue
        seen.add(file)
        if url.startswith("/view/"):
            bundles.append(url)
            continue
        body = fetch(base, url)
        dest = OUT / file
        dest.parent.mkdir(parents=True, exist_ok=True)
        if url.endswith(".css"):  # the style sheet's fonts, under /demo/ too
            for m in re.finditer(rb'url\("?(/static/[^)"]+)', body):
                queue.append(m.group(1).decode())
            body = re.sub(rb'url\(("?)/static/', lambda m: b"url(" + m.group(1) + f"{PREFIX}static/".encode(), body)
            dest.write_bytes(body)
        elif url.startswith(("/static/", "/logs/")):
            dest.write_bytes(body)
        else:
            text = body.decode("utf-8")
            queue += [html.unescape(m.group(2)) for m in LINK.finditer(text)]
            dest.write_bytes(rewrite(body, subjects))
        saved += 1
    for url in bundles:  # Inspect View: the bundle Inspect made for the run, with one shared copy of its assets
        fetch(base, url)
        _, alias, run_id = url.strip("/").split("/")[:3]
        made = data.cache_dir / "view" / f"{alias}__{run_id}"
        shared = OUT / "view" / "assets"
        if not shared.exists():
            shutil.copytree(made / "assets", shared)
        dest = OUT / "view" / alias / run_id
        shutil.copytree(made, dest, ignore=shutil.ignore_patterns("assets"))
        page = (dest / "index.html").read_text(encoding="utf-8")
        page = page.replace('"./assets/', f'"{PREFIX}view/assets/')
        # the bundle names the folder it was made from on this machine: only the relative logs folder is kept
        page = re.sub(r'"abs_log_dir": "[^"]*"', '"abs_log_dir": "logs"', page)
        (dest / "index.html").write_text(page, encoding="utf-8")
    (OUT / "static" / "demo.css").write_text(DEMO_CSS, encoding="utf-8")
    (OUT / "static" / "demo.js").write_text(DEMO_JS, encoding="utf-8")
    return saved, len(bundles)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", required=True, type=Path, help="a checkout of fluxorsoft/onedoorai at the released tag")
    ap.add_argument("--today", type=datetime.date.fromisoformat, default=datetime.date(2026, 12, 4))
    ap.add_argument("--port", type=int, default=8771)
    a = ap.parse_args(argv)
    import onedoorai

    work = Path(tempfile.mkdtemp(prefix="onedoorai-demo-"))
    data, made = make_data(a.src.resolve(), a.today, work)
    server, base = serve(data, a.port)
    try:
        listing = data.runs(1, 500)
        subjects = sorted({(r.get("subject") or r.get("alias")) for r in listing["runs"]})
        pages, views = build(data, base, subjects, listing["clouds"])
    finally:
        server.should_exit = True
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"onedoorai {onedoorai.__version__}: {len(made)} runs, {pages} files and {views} Inspect View bundles in "
          f"{OUT.relative_to(SITE)} ({size / 1e6:.1f} MB), today {a.today}")
    shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
