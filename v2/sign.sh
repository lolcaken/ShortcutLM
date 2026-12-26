#!/usr/bin/env bash
# Optional third-party signing for public release workflows only.
set -euo pipefail
mkdir -p shortcuts/release
for name in "$@"; do
 case "$name" in nano2|micro2|experimental2|nano|micro|experimental|Diagnostic|NanoFast|MicroFast|ExperimentalFast|NanoV4|MicroV4|ExperimentalV4|NanoV5|Nano51|FamilyNano51|FamilyMicro51|FamilyExperimental51|MicroAuto51|Micro51|Experimental51|Engine51|FamilyConversation56|FamilyShortcutLM56|FamilyNano56|FamilyMicro56|FamilyExperimental56|ShortcutLM-Diagnostics) ;; *) exit 2;; esac
 out="shortcuts/release/$name.shortcut"
 curl -fsS --max-time 360 --retry 2 -F "file=@shortcuts/generated/$name.shortcut" https://sign.shortcuty.app/api/v1/sign -o "$out.part"
 test "$(head -c4 "$out.part")" = AEA1
 mv "$out.part" "$out"
 wc -c "$out"
done
