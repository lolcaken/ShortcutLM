from pathlib import Path
import tarfile, re, math

out = Path("docs/assets")


def sprite(tar):
    icons = "arrow-up-right arrow-down arrow-right download github sun moon menu x chevron-down check cpu layers hard-drive activity file-text box book-open search square-pen message-circle arrow-up panel-left smartphone chart-no-axes-column flask-conical copy circle-help atom globe lightbulb".split()
    paths = []
    for n in icons:
        body = (
            tar.extractfile("package/icons/" + n + ".svg")
            .read()
            .decode()
            .split("<svg", 1)[1]
            .split(">", 1)[1]
            .split("</svg>")[0]
        )
        paths.append(f'<symbol id="{n}" viewBox="0 0 24 24">{body}</symbol>')
    (out / "icons-51.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg">' + "".join(paths) + "</svg>"
    )


with tarfile.open(".cache/51/icons.tgz") as tar:
    sprite(tar)
# Three offset neural state surfaces, with projected nodes.
svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 490"><defs><pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#839a90" opacity=".45"/></pattern></defs><rect width="560" height="490" fill="url(#dots)"/>'
]


def point(x, y, k):
    h = (
        (
            math.sin(x * 4.8 + y * 1.4 + k * 0.9) * math.cos(3 * y + 0.5 * k)
            + 0.6 * math.sin(y * 5 - x)
        )
        * (1 - x * x)
        * (1 - y * y)
    )
    return (280 + 118 * (x - y), 248 + 55 * (x + y) - 96 * k - 88 * h)


def xy(v):
    return f"{v[0]:.1f},{v[1]:.1f}"


for k, color in [(-1, "#c5d1c9"), (0, "#92b5ff"), (1, "#c3fa73")]:
    svg.append(f'<g stroke="#112923" stroke-linejoin="round" fill="{color}">')
    corners = " ".join(
        xy(point(x, y, k)) for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    )
    svg.append(f'<polygon points="{corners}" stroke-width="2"/>')
    for i in range(32):
        for dim in range(2):
            coords = [
                point(*(z if not dim else z[::-1]), k)
                for z in [(i / 16 - 1, j / 32 - 1) for j in range(65)]
            ]
            svg.append(
                '<polyline points="'
                + " ".join(map(xy, coords))
                + '" fill="none" stroke-width=".85"/>'
            )
    for x, y in [(1, 1), (-1, 1), (1, -1)]:
        a, b = point(x, y, k)
        if k > -1:
            svg.append(f'<path d="M{a} {b}v96" stroke-dasharray="4 4"/>')
        svg.append(f'<circle cx="{a}" cy="{b}" r="5" stroke-width="2" fill="#fff"/>')
    svg.append("</g>")
svg.append("</svg>")
(out / "mesh-51.svg").write_text("".join(svg))
