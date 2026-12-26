"""Original vector marks. Optional build dependency for raster export only."""

from pathlib import Path
from xml.sax.saxutils import escape
from p4.identity import FAMILY

MARKS = {
    "ShortcutLM": (
        "#101526",
        "#F6FAFF",
        """<g fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="67">
<path d="M726 244H434a134 134 0 0 0 0 268"/>
<path d="M298 780h292a134 134 0 0 0 0-268"/>
</g><path d="M389 513H635" stroke="#101526" stroke-width="143"/>
<path d="M397 512h5l60-128 95 256 60-128h10" stroke="currentColor" stroke-width="60" fill="none" stroke-linejoin="round" stroke-linecap="round"/>
<circle cx="746" cy="244" r="60" fill="#75B3FF"/><circle cx="278" cy="780" r="60" fill="#75B3FF"/>""",
    ),
    "Spark": (
        "#005DFF",
        "#FFFFFF",
        """<path d="M570 162 210 555h240l-34 307 398-433H552Z"/><path d="M255 282h84M297 240v84M698 733h68M732 699v68" stroke="currentColor" stroke-width="35" stroke-linecap="round"/>""",
    ),
    "Orbit": (
        "#6136D9",
        "#FFFFFF",
        """<circle cx="512" cy="512" r="103"/><g transform="rotate(-36 512 512)" stroke="currentColor" stroke-width="48" fill="none"><ellipse cx="512" cy="512" rx="387" ry="158"/><ellipse cx="512" cy="512" rx="242" ry="303"/></g><circle cx="754" cy="337" r="73" stroke="#6136D9" stroke-width="21"/>""",
    ),
    "Zenith": (
        "#FFCE51",
        "#241A05",
        """<path d="M512 132C546 390 603 458 850 507 603 553 546 624 512 879 478 624 421 553 174 507 421 458 478 390 512 132Z"/><circle cx="732" cy="276" r="49"/><path d="M243 717 291 672 337 720 289 766Z"/>""",
    ),
}
root = Path("docs/brand")


def render():
    import cairosvg

    root.mkdir(exist_ok=True)
    for name in ["ShortcutLM", *FAMILY]:
        base, fg, mark = MARKS[name]
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024"><title>{escape(name)}</title><path fill="{base}" d="M0 0h1024v1024H0z"/><g fill="{fg}">{mark.replace("currentColor",fg)}</g></svg>\n'
        (root / (name + ".svg")).write_text(svg)
        cairosvg.svg2png(bytestring=svg.encode(), write_to=str(root / (name + ".png")))


if __name__ == "__main__":
    render()
