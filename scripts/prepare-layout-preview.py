#!/usr/bin/env python3
"""Prepare a review-only layout plan from the current keymap and geometry."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
baseline = ROOT / "review/imperial44-original.keymap"
source = (baseline if baseline.exists() else ROOT / "config/imperial44.keymap").read_text()
geometry = json.loads((ROOT / "config/imperial44.json").read_text())
positions = geometry["layouts"]["default_transform"]["layout"]
current = []
for match in re.finditer(r"^        (\w+) \{\n(.*?)^        \};", source, re.M | re.S):
    body = match.group(2)
    binding_match = re.search(r"(?<![-\w])bindings\s*=\s*<(.*?)>;", body, re.S)
    if not binding_match:
        continue
    bindings = [" ".join(x.split()) for x in re.findall(r"&[^&<>]+", binding_match.group(1))]
    assert len(bindings) == 44, (match.group(1), len(bindings))
    current.append({"id": len(current), "name": match.group(1), "bindings": bindings})
assert len(current) == 6
assert len(positions) == 44

layer_remap = {1: 2, 2: 3, 3: 4, 4: 5, 5: 6}

def moved(layer, name):
    return {"name": name, "bindings": [
        re.sub(r"&(mo|tog) (\d+)", lambda m: f"&{m[1]} {layer_remap[int(m[2])]}", binding)
        for binding in layer["bindings"]
    ]}

draft = [
    moved(current[0], "Colemak-DH"),
    moved(current[0], "QWERTY"),
    moved(current[1], "Numbers & symbols"),
    moved(current[2], "Navigation & editing"),
    moved(current[3], "System"),
    moved(current[4], "Gaming"),
    moved(current[5], "Gaming numbers"),
]

# Official Colemak-DH Matrix letter placement; preserve the custom outer keys.
colemak = dict(zip(
    "Q W E R T Y U I O P A S D F G H J K L SEMI Z X C V B N M COMMA DOT FSLH".split(),
    "Q W F P B J L U Y SEMI A R S T G M N E I O Z X C D V K H COMMA DOT FSLH".split(),
))
draft[0]["bindings"] = [
    "&kp " + colemak.get(binding[4:], binding[4:]) if binding.startswith("&kp ") else binding
    for binding in draft[0]["bindings"]
]

# Confirmed: Ctrl moves to the far-left bottom key; the tap-dot binding is removed.
draft[2]["bindings"][24] = "&kp LEFT_CONTROL"
draft[2]["bindings"][26] = "&trans"

# Semantic review actions: implementation of the Mac editing mode is still pending.
for position, action in zip((25, 26, 27, 28), ("undo", "cut", "copy", "paste")):
    draft[3]["bindings"][position] = "@edit:" + action

# User-selected System positions: language and edit mode on the outer left,
# and the two manual typing-layout selectors together on the inner left.
draft[4]["bindings"][12] = "@mac-edit"
draft[4]["bindings"][17] = "@qwerty"
draft[4]["bindings"][24] = "@language"
draft[4]["bindings"][29] = "@colemak"
assert draft[4]["bindings"][5] == "&trans"
for position, action in {12: "@mac-edit", 17: "@qwerty", 24: "@language", 29: "@colemak"}.items():
    assert draft[4]["bindings"][position] == action
    assert draft[4]["bindings"].count(action) == 1

# Confirmed correction: Enter is on gaming NUMBERS at the left Space thumb key.
draft[6]["bindings"][40] = "&kp ENTER"
assert draft[5]["bindings"][37] == "&tog 5"
assert draft[5]["bindings"][40] == "&kp SPACE"
assert draft[6]["bindings"][37] == "&trans"
assert draft[6]["bindings"][40] == "&kp ENTER"
assert draft[2]["bindings"][24] == "&kp LEFT_CONTROL"
assert draft[2]["bindings"][26] == "&trans"
for i, layer in enumerate(draft):
    layer["id"] = i
    assert len(layer["bindings"]) == 44
    for binding in layer["bindings"]:
        if match := re.fullmatch(r"&(mo|tog) (\d+)", binding):
            assert int(match[2]) < len(draft)

data = {
    "status": "Approved layout compiled on 2026-11-30; basic typing confirmed by the owner",
    "geometry": positions,
    "current": current,
    "draft": draft,
    "currentForDraft": [0, 0, 1, 2, 3, 4, 5],
    "notes": {
        "colemak": "Approved Colemak-DH Matrix letters with the existing custom outer and thumb keys.",
        "modeControls": "System layer 4: Mac edit at left outer middle, Lang at left outer bottom, QW at left inner middle, CMK at left inner bottom (the Colemak V position). QW/CMK select firmware only; Lang changes firmware and sends GUI+Space.",
        "languageGesture": "GUI+Space invokes the same combined action as the System language key. Additional Ctrl/Alt/Shift modifiers retain their ordinary host meaning.",
        "macEditing": "Mac editing mode changes only the dedicated editing row; plain Ctrl stays Ctrl. It resets to Control mode after reboot.",
        "host": "Typing labels assume the host English layout is ordinary QWERTY. The language action assumes two sources and sends GUI+Space, as configured on your Windows/Mac hosts; Linux shortcut must match.",
        "transparency": "Blank or inherited positions fall through to the selected typing layer, or Gaming when viewing Gaming numbers.",
    },
}
destination = ROOT / "review"
destination.mkdir(exist_ok=True)
(destination / "imperial44-plan.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
template = (destination / "imperial44-layout.template.html").read_text()
assert template.count("__LAYOUT_DATA__") == 1
(destination / "imperial44-layout.html").write_text(template.replace(
    "__LAYOUT_DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
))
print("Prepared seven layers × 44 keys; confirmed Ctrl placement and gaming Enter/toggle positions.")
