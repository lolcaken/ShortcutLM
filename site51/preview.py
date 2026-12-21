"""Render the new preview separately so 5.1 links and comparisons stay usable."""

import json
from pathlib import Path


def section56(link, doc):
    data = json.loads(Path("docs/preview56.json").read_text())
    files = data["files"]
    app = files["ShortcutLM56.shortcut"]
    choices = "".join(
        f'<option value="{i}">{name}</option>' for i, name in enumerate(data["menus"])
    )
    panels = "".join(
        f'<ul id="menu56-{i}"'
        + (" hidden" if i else "")
        + ">"
        + "".join(f"<li>{label}</li>" for label in rows)
        + "</ul>"
        for i, rows in enumerate(data["menus"].values())
    )

    def listing(row):
        f = files[row["file"]]

        return f"""<article class="student">
        <div><h3>{row['tier']}</h3><span>{row['d']} channels · {row['active']:,} active coefficients per step</span></div>
        <dl><div><dt>New prompts</dt><dd>{row['fresh']} / 48 <small>5.1 scored {row['prior_fresh']}</small></dd></div>
        <div><dt>Historical accuracy</dt><dd>{row['legacy']/10624:.1%} <small>5.1 scored {row['previous']/10624:.1%}</small></dd></div>
        <div><dt>Warm actions</dt><dd>{row['warm']:,} <small>5.1 used {row['prior_warm']:,}</small></dd></div></dl>
        <p>{row['updated']:,} coefficients with training signal out of {row['stored']:,} stored. {row['positions']:,} training positions, including repeats. The selected checkpoint is step {row['best']:,} of {row['steps']:,}.</p>
        <div class="links">{link(f['url'],'Manual · '+row['file']+' · '+format(f['bytes']/1e6,'.2f')+' MB','','download')}</div></article>"""

    groups = "".join(
        '<div id="cards'
        + mode
        + '"'
        + (" hidden" if mode == "Direct" else "")
        + ">"
        + "".join(listing(m) for m in data["models"] if m["variant"] == mode)
        + "</div>"
        for mode in ("Compact", "Direct")
    )
    return f"""<section id="preview"><div class="tag">5.6 / Research preview {data['version'].split('.')[-1]}</div>
    <h2>One shortcut for all three models.</h2>
    <p>Switch between Nano, Micro and Experimental in Model Manager. This update keeps your weights and shows replies before saving chat history.</p>
    <div class="links">{link(app['url'],'Download ShortcutLM56 · '+str(round(app['bytes']/1000))+' KB','button','download')}{doc('docs/V56.md','Installation guide')}</div>
    <p><b>Keep 5.1 installed.</b> Physical iPhone testing is pending. The new models did better on 48 prompts and worse on the historical test. On 34 unfamiliar prompts, the best scored 6.</p>
    <div class="tour56"><ol class="steps">
    <li><b>Open in Files.</b> Add or replace ShortcutLM56. Check for 5.6 p{data['version'].split('.')[-1]}. Chat files may sync with iCloud. To opt out, choose Settings → Storage → Session only.</li>
    <li><b>Choose New Chat.</b> Start with Nano Compact, or choose Model Manager → Switch Model first. Tap Download weights for jsDelivr, or Manual for a matching file below.</li>
    <li><b>Keep typing to chat.</b> Send your next message or enter <code>/menu</code> to save the turn. Cancel leaves the last reply unsaved.</li></ol>
    <div class="map56"><label for="menu56">Inside the shortcut</label><select id="menu56">{choices}</select><div aria-live="polite">{panels}</div><small>Menu labels from the compiled workflow</small></div></div>
    <h3>Check your setup</h3>
    <p>If a save fails verification, chat continues. SLM-501 pauses history saves. SLM-601 keeps settings changes in this session. Open System Status → Refresh Status for battery, package integrity and timing. CPU, RAM and free space show N/A. Diagnostics &amp; Recovery runs the arithmetic self-test or opens Safe Mode.</p>
    <p>Automated tests exercised {data['branches']} menu choices in {data['sessions']} sessions using a Python action harness. These counts do not measure device performance.</p>
    <h3>Compare weights</h3><p>Try Nano Compact for new questions. Experimental Compact scored highest among the six on the historical test. Compact uses narrower networks. Direct continues training from 5.1. Both learned from SmolLM2 during development.</p>
    <div class="variant"><label for="student56">Compare students</label><select id="student56"><option>Compact</option><option>Direct</option></select></div>
    {groups}
    <small>Exact answers on 48 prompts and 10,624 historical questions. Warm actions count a second “hello” in the same session in the Python harness. All students use 2,048 output tokens and up to 32 input tokens.</small>
    <div class="links">{doc('docs/V56.md','Report and device tests')}{doc('docs/V56_RESEARCH.md','Training and results')}{link('preview56.json','Model data')}{link(files['manifest.json']['url'].rsplit('/',1)[0]+'/SHA256SUMS','Checksums')}</div></section>"""
