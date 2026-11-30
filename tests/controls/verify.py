"""Check actual ZMK HID events, including modifier release across a mode change."""
import re
import sys
from pathlib import Path

pattern = re.compile(
    r"hid_listener_keycode_(pressed|released): usage_page 0x07 keycode 0x([0-9A-Fa-f]+) "
    r"implicit_mods 0x([0-9A-Fa-f]+) explicit_mods 0x([0-9A-Fa-f]+)"
)
actual = [(m[1], int(m[2], 16), int(m[3], 16), int(m[4], 16))
          for m in pattern.finditer(Path(sys.argv[1]).read_text())]
expected = []

def pair(code, mods=0):
    expected.extend([("pressed", code, mods, 0), ("released", code, mods, 0)])

pair(0x2C)  # Space without GUI.
pair(0x04)  # Still Colemak's sentinel A.
expected.extend([("pressed", 0xE0, 0, 0), ("pressed", 0xE3, 0, 0)])
pair(0x2C)  # Ctrl+GUI+Space must not trigger the language macro.
expected.extend([("released", 0xE3, 0, 0), ("released", 0xE0, 0, 0)])
pair(0x04)  # Still Colemak after the modified host chord.
expected.append(("pressed", 0xE3, 0, 0))
pair(0x2C, 0x08)  # One GUI+Space chord from the gesture.
expected.append(("released", 0xE3, 0, 0))
pair(0x05)  # Now QWERTY's sentinel B.
pair(0x2C, 0x08)  # Dedicated language key.
pair(0x04)  # Back to Colemak.
pair(0x05)  # QW selector pressed twice stays QWERTY.
pair(0x04)  # CMK selector pressed twice stays Colemak.
for mods in (0x01, 0x08):
    for code in (0x06, 0x1B, 0x19, 0x1D):  # Copy, Cut, Paste, Undo.
        pair(code, mods)
pair(0x06, 0x08)  # Copy release must match its pre-toggle Command press.
pair(0x06, 0x01)  # Next Copy uses Control.
expected.append(("pressed", 0xE0, 0, 0))
pair(0x05)  # The literal Ctrl key is independent of Mac editing mode.
expected.append(("released", 0xE0, 0, 0))

if actual != expected:
    import difflib
    print("".join(difflib.unified_diff(
        [repr(x) + "\n" for x in expected], [repr(x) + "\n" for x in actual],
        fromfile="expected HID events", tofile="actual ZMK HID events")), end="")
    raise SystemExit(1)
print(f"PASS: {len(actual)} actual HID events; Space, language gesture/button, selectors, "
      "Ctrl/Command editing, held-key mode changes, and literal Ctrl.")
