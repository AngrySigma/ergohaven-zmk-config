# Local Imperial44 Wireless builds

This helper follows your `build.yaml` targets for the two halves without a Qube.
It uses the Docker image from [Ergohaven's reusable CI workflow](https://github.com/ergohaven/ergohaven-zmk/blob/main/.github/workflows/build-user-config.yml)
and downloads dependencies from your `config/west.yml`.

Original-layout validation on November 21, 2026: both halves built successfully
with Docker networking disabled. Both resulting UF2 files are byte for
byte identical to the successful [September 5 CI run](https://github.com/AngrySigma/ergohaven-zmk-config/actions/runs/33991066763).
Checksums and comparison results are saved in `backups/local-build-verification.json`.
That original keymap is preserved as `review/imperial44-original.keymap`.
The active `config/imperial44.keymap` now contains the approved seven-layer layout.
The optional RuEn build command has not yet been compiled locally; its original
CI firmware is preserved in `backups/` too.

## First run

From this repository, with Docker running and internet available:

```sh
bash scripts/local-build.sh setup
bash scripts/local-build.sh build
```

Setup may download several GB. It saves firmware source checkouts, an inventory
of the active dependencies' exact Git commits (`manifest-lock.yml`), and the build image ID under
`.local-build/`. Subsequent setup calls leave a completed workspace unchanged.
A failed setup can be retried, but its unfinished dependencies may advance.

The first setup fetches dependencies as they exist at setup time. With the
original configuration, this saved source/toolchain workspace reproduced the
September CI firmware exactly. A fresh setup in the future could resolve
different revisions. Keep this workspace and the known-working firmware ZIP.

## Make a change and build

Edit `config/imperial44.keymap`, then run:

```sh
bash scripts/local-build.sh build
```

The standard build uses your seven layers: Colemak-DH, QWERTY, numbers/symbols,
navigation/editing, system, gaming, and gaming numbers. The optional legacy RuEn build uses
`config/imperial44_ruen.keymap`:

```sh
bash scripts/local-build.sh build ruen
```

Build runs without network access and does not update dependencies. Both halves
are compiled before their output files are copied into `firmware-local/`.
Standard outputs are `imperial44_left-ergohaven-zmk.uf2` and
`imperial44_right-ergohaven-zmk.uf2`; the RuEn left file has `_ruen` after `left`.
Previously generated files remain if a later build fails: use them only after
the command reports that both builds succeeded.

The left build enables ZMK Studio over USB, matching your existing CI settings.
The helper does not flash the keyboard. Configuration changes to `west.yml`
require a separately prepared dependency workspace; the build command rejects
them rather than silently mixing them with the saved sources.

## Language and editing controls

Select ordinary English QWERTY on the computer: Colemak-DH is now implemented
in the keyboard. Leaving OS Colemak active would apply another rearrangement.

On either typing layer, GUI+Space (Windows+Space or Command+Space) toggles the
firmware typing layer and sends GUI+Space to the computer. The dedicated Lang
key on System does the same. This assumes two OS input sources already aligned
with the keyboard; there is no feedback from the OS. Chords with additional
Ctrl/Alt/Shift modifiers retain their ordinary host meaning.

Hold the numbers and navigation thumb keys to access System. Its left keys are:

| Row | Outer key | Inner key |
| --- | --- | --- |
| Middle | Mac edit | QWERTY only |
| Bottom | Language switch | Colemak only |

QWERTY/Colemak selectors affect the firmware only, so they can be used to
recover independently of the OS language selection. They do not reset Mac mode.
The keyboard starts in Colemak with Control-based editing shortcuts after a
reboot. Mac edit selects Command-based Undo/Cut/Copy/Paste on Navigation;
physical Ctrl and Command keys keep their ordinary meanings. Mac editing mode
is retained while switching typing layers but resets on reboot.

On Numbers, the far-left bottom key is plain Ctrl and the old Ctrl/Dot position
is transparent. The gaming toggle remains at the bottom-right main key.
Gaming numbers puts Enter on the left Space thumb position.

The small local module (`zephyr/module.yml`, `CMakeLists.txt`, `dts/`, and `src/`)
implements the dedicated editing shortcuts. Keep it with the keymap when making
a backup. The reusable Ergohaven CI workflow detects the root module, and the
local helper loads it explicitly.

Run the integration test in the same offline container:

```sh
bash scripts/local-build.sh test
```

It runs actual ZMK on `native_posix_64` and checks 50 emitted HID events:
ordinary Space, the language gesture/button, idempotent manual selectors,
Control/Command shortcuts, a mode change while Copy is held, and literal Ctrl.
The test does not verify how a particular OS/application interprets the events.

## Keep a complete backup

After a successful build, preserve this whole repository folder, including
`.local-build/`, its hidden `.west` directory, and the dependency Git directories.
The exact Docker image has already been exported to
`backups/zmk-build-image.tar.gz` (about 745 MiB), and the compressed archive passed
an integrity check. The original CI ZIP, extracted Imperial44 UF2 files, build
provenance, dependency lock file, and local verification results are in `backups/`.

To export the Docker image again, run from this repository:

```sh
bash -o pipefail -c 'docker image save "$(cat .local-build/image-id)" | gzip -1 > backups/zmk-build-image.tar.gz'
```

Move that image archive and a copy/archive of the repository folder to backup
storage. The image archive alone does not include the bind-mounted source files.
The large workspace and generated firmware are ignored by Git, so pushing the
repository does not back them up. Keep the original working firmware ZIP too.

To restore on a compatible x86-64 Linux Docker host, restore the folder and run:

```sh
docker image load -i backups/zmk-build-image.tar.gz
bash scripts/local-build.sh build
```

Do not run setup again when restoring a completed workspace. Retain a tested
image and source workspace together so a future build does not depend on remote
repositories, tags, package downloads, or GitHub Actions.
