"""Resolve dataset-card metadata for screening only, without loading their data."""

import json, subprocess
from pathlib import Path

sources = [
    "SimpleStories/SimpleStories",
    "roneneldan/TinyStories",
    "BabyLM-community/babylm-training-data",
    "HuggingFaceFW/fineweb-edu",
    "HuggingFaceTB/cosmopedia",
    "wikimedia/wikipedia",
    "open-web-math/open-web-math",
    "allenai/openbookqa",
    "tau/commonsense_qa",
    "allenai/ai2_arc",
    "ybisk/piqa",
    "conceptnet5/conceptnet5",
    "OpenAssistant/oasst1",
]
out = {}
for name in sources:
    try:
        data = json.loads(
            subprocess.check_output(
                [
                    "curl",
                    "-fsSL",
                    "--max-time",
                    "15",
                    "https://huggingface.co/api/datasets/" + name,
                ]
            )
        )
        out[name] = dict(
            revision=data["sha"],
            license=data.get("cardData", {}).get("license"),
            gated=data["gated"],
        )
    except (ValueError, subprocess.CalledProcessError, KeyError):
        out[name] = dict(status="unresolved")
Path("v5/cards.json").write_text(json.dumps(out, indent=2))
