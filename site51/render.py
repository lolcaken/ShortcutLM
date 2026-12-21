from pathlib import Path
import json, hashlib, re, html

d = Path("docs")
r = json.loads((d / "registry.json").read_text())
models = r["models"][:3]
files = r["files"]
repo = "https://github.com/lolcaken/ShortcutLM"


def icon(n):
    return f'<svg aria-hidden="true" class="icon"><use href="assets/icons-51.svg?v=2#{n}"/></svg>'


def link(url, text, cls="", i="arrow-up-right"):
    return f'<a class="{cls}" href="{url}">{text}{icon(i)}</a>'


def download(key, text, cls=""):
    return link(files[key]["url"], text, cls, "download")


def doc(path, title):
    return link(repo + "/blob/main/" + path, title)


def metrics(items):
    return (
        "<dl>"
        + "".join(f"<div><dt>{label}</dt><dd>{val}</dd></div>" for label, val in items)
        + "</dl>"
    )


def mb(k):
    return f"{files[k]['bytes']/1e6:.2f} MB"


def frac(m):
    return f"{100*m['correct']/m['n']:.1f}%"


def bar(label, n, top, unit):
    return f'<div class="bar"><span>{label}</span><div><i style="width:{100*n/top:.3f}%"></i></div><strong>{unit}</strong></div>'


def article(m):
    k = m["shortcut"]
    p = m["package"]
    note = (
        "Includes weights. One download."
        if m["embedded"]
        else "Choose Micro Auto for a one-time download at startup. For manual setup, get both the manual shortcut and JSON."
        if m["name"] == "Micro"
        else "Save both downloads in Files. Open the shortcut and select the matching JSON."
    )
    info = metrics(
        [
            ("Learned parameters", f"{m['parameters']:,}"),
            ("Active per step, max", f"{m['active']:,}"),
            ("Pretraining positions", f"{m['positions']:,}"),
            ("Tuning positions", f"{m['qa_positions']:,}"),
            ("Output vocabulary", f"{m['vocabulary']:,}"),
            ("Input token limits", " / ".join(map(str, m["context"]))),
            ("Exact matches", f"{m['correct']:,} / {m['n']:,}"),
            ("Independent probes", f"{m['probes']} / 20"),
        ]
    )
    return f"""<details id="{m['name']}"><summary><strong>{m['name']}</strong><span>{m['parameters']/1e6:.2f}M</span><span>{frac(m)}</span><span>{'Standalone' if m['embedded'] else 'Local JSON'}</span>{icon('chevron-down')}</summary>
 <div class="detail">{info}<aside><b>{m['status']}</b><p>{note}</p><div class="links">{download('MicroAuto51.shortcut','Micro Auto','button') if m['name']=='Micro' else ''}{download(k,'Manual · '+mb(k) if m['name']=='Micro' else 'Shortcut · '+mb(k),'button')}{download(p,'Weights · '+mb(p))}</div></aside></div></details>"""


def section(i, name, heading):
    return f'<section id="{name.lower()}"><div class="tag">0{i} / {name}</div><h2>{heading}</h2>'


def version(file):
    return file + "?v=" + hashlib.sha256((d / file).read_bytes()).hexdigest()[:10]


nav = "".join(
    f'<a href="#{key}">{icon(symbol)}{label}</a>'
    for key, symbol, label in [
        ("guide", "message-circle", "How to chat"),
        ("models", "box", "Models"),
        ("downloads", "download", "Downloads"),
        ("benchmarks", "chart-no-axes-column", "Benchmarks"),
        ("architecture", "cpu", "Architecture"),
        ("research", "flask-conical", "Research"),
    ]
)
brand = (
    '<a href="#home" class="brand"><span class="mark">'
    + icon("layers")
    + "</span>ShortcutLM</a>"
)
target = "".join(
    f"<details><summary><strong>{m['name']}</strong><span>{m['target']/1e6:,.0f}M goal</span><span>—</span><span>Research</span>{icon('chevron-down')}</summary><p>Research target only. No trained checkpoint, benchmark or download. Larger models need more training data and a way to load smaller portions of the weights.</p></details>"
    for m in r["models"][3:]
)
a = sorted(models, key=lambda m: m["correct"], reverse=True)
s = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ShortcutLM — Offline language models for Apple Shortcuts</title>
<meta name="description" content="Explore three trained language models that generate text locally with Apple Shortcuts. Download signed research builds, inspect benchmarks and reproduce training.">
<meta property="og:title" content="ShortcutLM · On-device language research"><meta property="og:description" content="Learned weights. Native Shortcuts actions. Offline text generation.">
<meta property="og:image" content="https://lolcaken.github.io/ShortcutLM/assets/social-51.png?v=2"><meta property="og:type" content="website"><meta property="og:url" content="https://lolcaken.github.io/ShortcutLM/">
<link rel="canonical" href="https://lolcaken.github.io/ShortcutLM/"><link rel="stylesheet" href="{version('assets/style-51.css')}"><script defer src="{version('assets/site-51.js')}"></script></head>
<body id="top"><a class="skip" href="#main">Skip to content</a>
<aside id="rail"><div class="railTop">{brand}<button class="compact" id="collapse" aria-label="Close sidebar">{icon('panel-left')}</button></div>
<nav id="nav" aria-label="Workspace"><a id="new" href="#home">{icon('square-pen')}New prompt</a><a href="#search">{icon('search')}Search lab<kbd>⌘ K</kbd></a><small>Explore</small>{nav}</nav>
<div class="bottom">{link(repo,'GitHub','','github')}<button id="theme">{icon('sun')}{icon('moon')}<span>Switch theme</span></button></div></aside>
<button id="shade" hidden aria-label="Dismiss sidebar"></button>
<header><button id="expand" aria-controls="rail" aria-expanded="false" aria-label="Navigation">{icon('panel-left')}</button><a class="title" href="#home">ShortcutLM <span>5.1</span></a>
{download('Nano51.shortcut','Get Nano','button')}</header>
<main id="main" class="wrap" tabindex="-1">
<div id="home">
<div class="stage">
<div class="orb" aria-hidden="true">{icon('layers')}</div>
<h1>What would you like to ask?</h1>
<p id="intro">Prepare a prompt here. Chat offline in Apple Shortcuts.</p>
<form id="composer">
<textarea rows="2" id="question" aria-label="Prompt for Shortcuts" placeholder="Write a prompt for your iPhone…" maxlength="700" required></textarea>
<div class="controls">
<label class="picker">{icon('cpu')}<select aria-label="Choose installed model" id="model">{''.join('<option value="'+m['name']+'">'+m['name']+' 5.1</option>' for m in models)}<option value="MicroAuto">Micro Auto</option></select>{icon('chevron-down')}</label>
<a id="find" href="#search">{icon('search')}Search lab</a>
<button class="send" aria-label="Copy prompt and show next steps" title="Copy prompt and show next steps">{icon('arrow-up')}</button>
</div></form>
<div id="suggestions"><button>{icon('globe')}Why is the sky blue?</button><button>{icon('lightbulb')}Tell me a joke</button><button>{icon('book-open')}Tell me a story</button></div>
<a class="guideLink" href="#guide">{icon('smartphone')}How to chat on iPhone {icon('arrow-right')}</a>
</div>
<small class="notice">No web inference. Replies run on your iPhone and can be incorrect. Device testing is pending.</small>
</div>
<dialog id="handoff" aria-labelledby="handoffTitle"><button id="closeDialog" aria-label="Close">{icon('x')}</button><h2 id="handoffTitle">Continue on iPhone</h2><p id="copyStatus" role="status"></p><blockquote id="preview"></blockquote>
<p id="nextStep"></p><div class="links"><a class="button" id="launch">Open Shortcuts {icon('arrow-up-right')}</a><a id="setup" href="#guide">Install guide</a></div>
<small>If the shortcut has a different name, open it from your Shortcuts library.</small></dialog>
<section id="search"><div class="tag">ShortcutLM</div><h2>Search lab</h2><input type="search" id="query" aria-label="Search the project" placeholder="Search models, downloads and guides…"><div id="results" aria-live="polite"></div></section>
<section id="guide"><div class="tag">Getting started</div><h2>How to chat on iPhone</h2>
<p>Start with Nano. The weights are included, so you only need one file.</p>
<div class="links">{download("Nano51.shortcut","Get Nano 5.1","button")}{link('#downloads','Diagnostics and other downloads','','arrow-right')}</div>
<ol class="steps">
<li><b>Add the shortcut.</b> Open the download in Files, review the actions, and tap Add Shortcut.</li>
<li><b>Run Nano51.</b> In the Shortcuts app, tap the tile itself. The three dots open the editor. If you see the editor, tap ▶ to run it.</li>
<li><b>Choose Chat with AI.</b> Type or paste your message and tap Done. Try “my hat is red”.</li>
<li><b>Choose Follow up.</b> Ask “what color is it?” The model sees the previous question. Choose Ask again for a fresh prompt, or Done to exit.</li>
</ol><article id="micro-help"><h3>Chat with Micro</h3>
<p><b>Recommended for a new install</b> · Micro Auto downloads the same model once and opens the message box directly. The original Micro51 shortcut stays separate.</p>
<div class="links">{download("MicroAuto51.shortcut","Get Micro Auto","button")}</div>
<ol class="steps">
<li>Open <b>MicroAuto51.shortcut</b> from Files, review its actions and tap <b>Add Shortcut</b>.</li>
<li>While online, run the <b>MicroAuto51</b> tile. Allow GitHub downloads and Shortcuts folder access if asked. Wait for the 42.7 MB model to download and verify.</li>
<li>Type your message in <b>Chat with Micro</b> and tap <b>Done</b>. Use <b>Follow up</b> for a related question.</li>
</ol>
<p>The default Shortcuts folder may be in iCloud Drive. In Files, keep <code>ShortcutLM-Micro51-feb49e9e.txt</code> downloaded to use it offline. Physical iPhone testing is pending.</p>
<h3>Using the original Micro51?</h3><p>The manual version needs two files. If the blue Micro51 tile is already in Shortcuts, download only the weights.</p>
<div class="links">{download('Micro51.json','Micro51.json · '+mb('Micro51.json'),'button')}{download('Micro51.shortcut','Micro51 shortcut')}</div>
<ol class="steps">
<li>In Safari, touch and hold the <b>Micro51.json</b> link and choose <b>Download Linked File</b>. Wait for it to finish. In Files, save it under <b>On My iPhone</b>.</li>
<li>Tap <b>Micro51</b> in Shortcuts. Choose <b>Open installed model</b> and select <b>Micro51.json</b>. The diagnostic probe, ZIP and shortcut files cannot load the model.</li>
<li>Choose <b>Chat with AI</b>. Type a short message and tap <b>Done</b>. Choose <b>Follow up</b> for a related question.</li>
</ol>
<h3>“File checksum failed”?</h3>
<p>Check the exact file you selected. This checks its size and SHA-256 in your browser. Your file stays on this device.</p>
<label for="verifyFile">Select the downloaded weights</label><input type="file" id="verifyFile"><p id="fileResult" role="status"></p>
</article>
<p>Using Experimental or Engine51? Choose <b>Open installed model</b> and select the matching JSON in Files first. Store it in On My iPhone for offline use.</p>
<p>If the older NanoV5 reports zero weights, install Nano51 from this page. Run Diagnostics and look for −62. iPhone compatibility is still being tested.</p>
{link('#home','Prepare a prompt','button','arrow-right')}</section>
{section(1,'Models','Choose a model.')}
<p>Start with Nano for a single-file install. Micro Auto downloads its own weights. The manual builds load a local JSON file. Expand a row for specifications and downloads.</p>
<div class="label"><span>Model</span><span>Parameters</span><span>Exact match</span><span>Storage</span></div>
{''.join(map(article,models))}{target}
<small>{r['compatibility']}. Ultra and Titan are untrained research targets.</small></section>
{section(2,'Benchmarks','What the models got right.')}
<div class="split"><div><p>On the same {a[0]['n']:,} questions, {a[0]['name']} matched {frac(a[0])} of reference answers. Most questions follow a small set of templates.</p>
<p>New wording is harder. The best score on 20 additional prompts was {max(m['probes'] for m in a)}/20. Results come from the Python reference and action harness. On-device speed and memory are unknown.</p>
{doc('benchmarks/51','Inspect raw results')}</div>
<div class="chart"><label for="metric">Compare by</label><select id="metric"><option value="correct">Exact match</option><option value="probes">New prompts</option><option value="bytes">Weight package size</option><option value="actions">Estimated actions · hello</option><option value="positions">Pretraining positions</option><option value="steps">Tuning steps</option></select>
<div id="bars" aria-live="polite">{''.join(bar(m['name'],m['correct'],m['n'],frac(m)) for m in models)}</div><small id="caption">Exact answers on 10,624 historical prompts.</small></div></div>
<div class="paper"><div class="tag">A question the models hadn't seen</div><h3>“Why does the sky appear blue?”</h3>
{''.join('<div class="quote"><b>'+m['name']+'</b><code>'+html.escape(m['sky'])+'</code></div>' for m in models)}<p>All three learned the familiar training question “Why is the sky blue?” Only Micro gave the expected explanation for this paraphrase.</p></div></section>
{section(3,'Architecture','Inside a single reply.')}
<figure class="arch"><img src="{version('assets/mesh-51.svg')}" alt="Three stacked recurrent model surfaces" width="560" height="490"></figure><div class="flow" role="list">{''.join(f'<div role="listitem">{icon(i)}<h3>{title}</h3><p>{desc}</p></div>' for i,title,desc in [('file-text','Tokenize','Read lowercase words and digit pairs. Unfamiliar words can fall back to their first letter.'),('hard-drive','Select weights','Look up a trained row using the word and the previous initial. Decode its numeric array.'),('cpu','Update state','Gate the previous state, add a learned offset and mix neighboring channels.'),('activity','Predict a token','Eleven bits select a token. A stop score ends the reply. Otherwise the token feeds back into the state.')])}</div>
<p>Training runs on a computer. The compiler emits lists, dictionaries, arithmetic and control flow as Apple Shortcuts actions. The model needs no network connection once its files are stored locally.</p>{doc('docs/V51.md','Read the runtime report')}</section>
{section(4,'Downloads','Run it on your iPhone.')}
<div class="split" id="install"><ol><li><b>Check the runtime.</b> Save the diagnostic and probe in Files → On My iPhone. Add the shortcut and run it in Airplane Mode. Choose Open probe.json. Check for 16 passes including −62.</li>
<li><b>Add a model.</b> Open Nano in Files and review its actions. For Micro or Experimental, save the matching JSON too. The shared engine accepts all three packages.</li>
<li><b>Start a chat.</b> Try “my hat is red”, then Follow up → “what color is it”. Only the last question carries over. Ask again starts fresh.</li></ol>
<div class="downloads">{download('ShortcutLM-Diagnostics.shortcut','Diagnostics')}{download('probe.json','Diagnostic file · probe.json')}{download('MicroAuto51.shortcut','Micro Auto · automatic setup')}{download('Engine51.shortcut','Shared engine')}{link('#models','All models and weights','','arrow-right')}{download('ShortcutLM-5.1.zip','5.1 RC1 ZIP · manual builds')}{download('SHA256SUMS','SHA-256 checksums')}{link(repo+'/releases','Previous releases')}</div></div>
<p>Earlier V5 builds returned zero weights on iPhone. This candidate uses explicit numeric arrays. If a check fails, record the test ID and device language before sharing a report. Leave private prompts out.</p>{doc('docs/V51.md','Installation and troubleshooting')}</section>
{section(5,'Research','Reproduce the work.')}
<div class="split"><div><p>We reused Nano’s original training run and trained two larger models from scratch. Micro scored below Nano on the historical test despite having more parameters. We publish those regressions alongside improvements.</p>
<div class="downloads">{doc('v51/DATA.md','Datasets and licensing')}{doc('v51/train.py','Training code')}{doc('docs/V51.md','Architecture and reproducibility')}{doc('PROGRESS.md','Progress and limitations')}{link(version('registry.json'),'Model registry')}</div></div>
<div class="history"><h3>Release history</h3>
{''.join('<p><b>'+key+'</b><span>'+desc+'</span></p>' for key,desc in [('5.1 RC1','Numeric arrays, local packages and three trained models.'),('V5','Sparse routing and one-turn follow-ups.'),('V4.1','Session menus and diagnostics.'),('V4','Word and phrase routing.'),('Fast','Recurrent decoding for short replies.'),('V2','Public pretraining and staged instruction tuning.'),('V1','First native transformer workflows.')])}{doc('CHANGELOG.md','Full changelog')}</div></div></section></main>

<script type="application/json" id="registry">{json.dumps(r,separators=(',',':'))}</script></body></html>"""
(d / "index.html").write_text(s)
