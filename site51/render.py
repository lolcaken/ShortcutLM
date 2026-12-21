from pathlib import Path
import json, hashlib, re, html

d = Path("docs")
r = json.loads((d / "registry.json").read_text())
models = r["models"][:3]
files = r["files"]
repo = "https://github.com/lolcaken/ShortcutLM"


def icon(n):
    return f'<svg aria-hidden="true" class="icon"><use href="assets/icons-51.svg#{n}"/></svg>'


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
 <div class="detail">{info}<aside><b>{m['status']}</b><p>{note}</p><div class="links">{download(k,'Shortcut · '+mb(k),'button')}{download(p,'Weights · '+mb(p))}</div></aside></div></details>"""


def section(i, name, heading):
    return f'<section id="{name.lower()}"><div class="tag">0{i} / {name}</div><h2>{heading}</h2>'


def version(file):
    return file + "?v=" + hashlib.sha256((d / file).read_bytes()).hexdigest()[:10]


nav = "".join(
    f'<a href="#{s.lower()}">{s}</a>'
    for s in ["Models", "Benchmarks", "Architecture", "Downloads", "Research"]
)
brand = (
    '<a href="#top" class="brand"><span class="mark">'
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
<meta property="og:image" content="https://lolcaken.github.io/ShortcutLM/assets/social-51.png"><meta property="og:type" content="website"><meta property="og:url" content="https://lolcaken.github.io/ShortcutLM/">
<link rel="canonical" href="https://lolcaken.github.io/ShortcutLM/"><link rel="stylesheet" href="{version('assets/style-51.css')}"><script defer src="{version('assets/site-51.js')}"></script></head>
<body id="top"><a class="skip" href="#main">Skip to content</a><header><div class="wrap">{brand}<nav id="nav">{nav}</nav><div class="tools"><a href="{repo}" aria-label="GitHub repository">{icon('github')}</a><button id="theme" aria-label="Switch color theme">{icon('sun')}{icon('moon')}</button><button id="expand" aria-controls="nav" aria-expanded="false" aria-label="Navigation">{icon('menu')}</button></div></div></header>
<main id="main" class="wrap"><div class="hero"><div><div class="tag"><i></i> 5.1 / release candidate 01</div>
<h1>Language models<br>in Airplane Mode<span>.</span></h1>
<p>ShortcutLM runs small neural networks inside Apple Shortcuts. Every token comes from learned weights and native actions on your iPhone.</p>
<div class="links">{download('Nano51.shortcut','Get Nano 5.1','button')}{link('#install','Install guide','','arrow-down')}</div>
<small>Signed files · iPhone runtime verification pending</small></div>
<figure><img width="560" height="490" src="{version('assets/mesh-51.svg')}" alt="Illustration of three stacked, curved meshes representing the model family"><figcaption>SLM — 05.1 <span>Recurrent models / 03</span></figcaption></figure></div>
{section(1,'Models','Choose a model.')}
<p>Start with Nano for a single-file install. The larger builds load a local weight package. Expand a row for specifications and downloads.</p>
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
<div class="flow" role="list">{''.join(f'<div role="listitem">{icon(i)}<h3>{title}</h3><p>{desc}</p></div>' for i,title,desc in [('file-text','Tokenize','Read lowercase words and digit pairs. Unfamiliar words can fall back to their first letter.'),('hard-drive','Select weights','Look up a trained row using the word and the previous initial. Decode its numeric array.'),('cpu','Update state','Gate the previous state, add a learned offset and mix neighboring channels.'),('activity','Predict a token','Eleven bits select a token. A stop score ends the reply. Otherwise the token feeds back into the state.')])}</div>
<p>Training runs on a computer. The compiler emits lists, dictionaries, arithmetic and control flow as Apple Shortcuts actions. The model needs no network connection once its files are stored locally.</p>{doc('docs/V51.md','Read the runtime report')}</section>
{section(4,'Downloads','Run it on your iPhone.')}
<div class="split" id="install"><ol><li><b>Check the runtime.</b> Save the diagnostic and probe in Files → On My iPhone. Add the shortcut and run it in Airplane Mode. Choose Open probe.json. Check for 16 passes including −62.</li>
<li><b>Add a model.</b> Open Nano in Files and review its actions. For Micro or Experimental, save the matching JSON too. The shared engine accepts all three packages.</li>
<li><b>Start a chat.</b> Try “my hat is red”, then Follow up → “what color is it”. Only the last question carries over. Ask again starts fresh.</li></ol>
<div class="downloads">{download('ShortcutLM-Diagnostics.shortcut','Diagnostics')}{download('probe.json','Diagnostic file · probe.json')}{download('Engine51.shortcut','Shared engine')}{link('#models','All models and weights','','arrow-right')}{download('ShortcutLM-5.1.zip','Complete release ZIP')}{download('SHA256SUMS','SHA-256 checksums')}{link(repo+'/releases','Previous releases')}</div></div>
<p>Earlier V5 builds returned zero weights on iPhone. This candidate uses explicit numeric arrays. If a check fails, record the test ID and device language before sharing a report. Leave private prompts out.</p>{doc('docs/V51.md','Installation and troubleshooting')}</section>
{section(5,'Research','Reproduce the work.')}
<div class="split"><div><p>We reused Nano’s original training run and trained two larger models from scratch. Micro scored below Nano on the historical test despite having more parameters. We publish those regressions alongside improvements.</p>
<div class="downloads">{doc('v51/DATA.md','Datasets and licensing')}{doc('v51/train.py','Training code')}{doc('docs/V51.md','Architecture and reproducibility')}{doc('PROGRESS.md','Progress and limitations')}{link(version('registry.json'),'Model registry')}</div></div>
<div class="history"><h3>Release history</h3>
{''.join('<p><b>'+key+'</b><span>'+desc+'</span></p>' for key,desc in [('5.1 RC1','Numeric arrays, local packages and three trained models.'),('V5','Sparse routing and one-turn follow-ups.'),('V4.1','Session menus and diagnostics.'),('V4','Word and phrase routing.'),('Fast','Recurrent decoding for short replies.'),('V2','Public pretraining and staged instruction tuning.'),('V1','First native transformer workflows.')])}{doc('CHANGELOG.md','Full changelog')}</div></div></section></main>
<footer class="wrap">{brand}{link(repo,'GitHub')}{doc('LICENSE','License')}</footer>
<script type="application/json" id="registry">{json.dumps(r,separators=(',',':'))}</script></body></html>"""
(d / "index.html").write_text(s)
