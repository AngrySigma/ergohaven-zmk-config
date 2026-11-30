# Imperial44 Wireless configuration

Personal Colemak-DH Matrix firmware for both halves of the Ergohaven Imperial44
Wireless, based on Ergohaven's ZMK configuration.

- [Firmware downloads and standalone HTML preview](https://github.com/AngrySigma/ergohaven-zmk-config/releases)
- [Interactive layout preview](review/imperial44-preview.html): download the HTML
  file and open it locally in a browser; no server or internet connection needed.
- [Build, controls and backup instructions](LOCAL_BUILD.md)
- [Active keymap](config/imperial44.keymap)

## Layout

| Layer | Purpose |
| --- | --- |
| 0 | Colemak-DH typing |
| 1 | QWERTY / secondary-language passthrough |
| 2 | Numbers and symbols |
| 3 | Navigation, mouse and editing shortcuts |
| 4 | F-keys, Bluetooth, media and mode controls |
| 5 | Gaming |
| 6 | Gaming numbers, with Enter on the left Space thumb key |

Use ordinary English QWERTY in the OS: the keyboard implements Colemak itself.
GUI+Space switches the firmware typing layout and sends GUI+Space to switch
the OS input source. This assumes two input sources already in sync. Manual
QWERTY/Colemak selectors change only the keyboard layout.

Hold the numbers and navigation thumb keys to access System. Its outer left
middle key toggles Mac editing mode: dedicated Undo/Cut/Copy/Paste use Command
instead of Control, while literal modifier keys keep their ordinary meanings.
Editing mode resets to Control after reboot.

## Build and verification

```sh
bash scripts/local-build.sh setup
bash scripts/local-build.sh test
bash scripts/local-build.sh build
```

Setup downloads the build image and dependencies. Test and build use the saved
environment with container networking disabled. Both halves compile locally;
the native ZMK integration test checks 50 actual HID key events. Basic typing
from the flashed keyboard has been confirmed by the owner.

The exact dependency revisions used for the working build are recorded in
[firmware-sources.lock.yml](firmware-sources.lock.yml). This is an archival
record; a fresh setup currently follows `config/west.yml`, whose branch-based
dependencies can advance. Preserve the full local workspace and exported image
for offline reproduction, as described in the build instructions.

Generated UF2 files, build dependencies and large local backups are excluded
from Git. Tested UF2 files are published as release assets.
