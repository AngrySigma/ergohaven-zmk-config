#!/usr/bin/env bash
set -euo pipefail

repo_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
workspace_dir="$repo_dir/.local-build"
action=${1:-help}
profile=${2:-standard}

usage() {
    cat <<'EOF'
Usage: bash scripts/local-build.sh setup
       bash scripts/local-build.sh build [standard|ruen]
       bash scripts/local-build.sh test

setup: Download the CI build image and firmware dependencies (requires internet).
build: Build both Imperial44 halves with the saved image and sources, offline.
       standard uses config/imperial44.keymap; ruen uses imperial44_ruen.keymap.
test:  Run the language and editing-mode integration test in native ZMK, offline.
EOF
}

case "$action" in
    help|-h|--help) usage; exit 0 ;;
    setup|build|test) ;;
    *) usage >&2; exit 2 ;;
esac
case "$profile" in
    standard|ruen) ;;
    *) usage >&2; exit 2 ;;
esac

command -v docker >/dev/null || { echo 'Docker is required.' >&2; exit 1; }
docker info >/dev/null

if [[ "$action" == setup ]]; then
    if [[ -f "$workspace_dir/ready" ]]; then
        echo 'Dependencies are already saved. Use the build command.'
        exit 0
    fi
    mkdir -p "$workspace_dir" "$repo_dir/firmware-local"
    # Resolve the same image tag used by CI once, then retain its immutable ID.
    docker pull zmkfirmware/zmk-build-arm:stable
    docker image inspect --format '{{.Id}}' zmkfirmware/zmk-build-arm:stable \
        > "$workspace_dir/image-id"
    docker image inspect --format '{{json .RepoDigests}}' zmkfirmware/zmk-build-arm:stable \
        > "$workspace_dir/image-digests.json"
    git -C "$repo_dir" rev-parse HEAD > "$workspace_dir/config-commit.txt"
else
    [[ -f "$workspace_dir/ready" ]] || {
        echo 'Run setup first.' >&2
        exit 1
    }
fi

image_id=$(cat "$workspace_dir/image-id")
docker_args=(run --rm -i --pull=never --user "$(id -u):$(id -g)"
    --mount "type=bind,src=$repo_dir,dst=/input,readonly"
    --mount "type=bind,src=$workspace_dir,dst=/work"
    --mount "type=bind,src=$repo_dir/firmware-local,dst=/output"
    --workdir /work
    --env XDG_CACHE_HOME=/tmp/cache
    --env ZEPHYR_BASE=/work/zephyr)
if [[ "$action" != setup ]]; then
    docker_args+=(--network none)
fi

docker "${docker_args[@]}" "$image_id" bash -s -- "$action" "$profile" <<'CONTAINER'
set -euo pipefail
action=$1
profile=$2

if [[ "$action" == setup ]]; then
    mkdir -p config
    cp -a /input/config/. config/
    if [[ ! -d .west ]]; then
        west init -l config
    fi
    west update
    west manifest --freeze --active-only > manifest-lock.yml.tmp
    mv manifest-lock.yml.tmp manifest-lock.yml
    touch ready
    echo 'Sources saved. Next: bash scripts/local-build.sh build'
    exit 0
fi

if ! cmp -s /input/config/west.yml config/west.yml; then
    echo 'config/west.yml changed since setup; the saved dependencies no longer match.' >&2
    exit 1
fi
cp -a /input/config/. config/
if [[ "$action" == test ]]; then
    west build -p always -s zmk/app -d build/tests/controls -b native_posix_64 -- \
        -DZephyr_DIR=/work/zephyr/share/zephyr-package/cmake \
        -DZEPHYR_TOOLCHAIN_VARIANT=host \
        -DZMK_CONFIG=/input/tests/controls -DZMK_EXTRA_MODULES=/input
    build/tests/controls/zephyr/zmk.exe > controls-events.log
    python3 /input/tests/controls/verify.py controls-events.log
    exit 0
fi
keymap=imperial44
suffix=
if [[ "$profile" == ruen ]]; then
    keymap=imperial44_ruen
    suffix=_ruen
fi

# Match the two non-Qube entries in build.yaml. Keep independent build folders.
west build -p always -s zmk/app -d "build/$profile/left" -b ergohaven \
    -S studio-rpc-usb-uart -- \
    -DZephyr_DIR=/work/zephyr/share/zephyr-package/cmake \
    -DZMK_EXTRA_MODULES=/input \
    -DZMK_CONFIG=/work/config -DSHIELD=imperial44_left \
    "-DKEYMAP_FILE=/work/config/$keymap.keymap" -DCONFIG_ZMK_STUDIO=y
west build -p always -s zmk/app -d "build/$profile/right" -b ergohaven -- \
    -DZephyr_DIR=/work/zephyr/share/zephyr-package/cmake \
    -DZMK_EXTRA_MODULES=/input \
    -DZMK_CONFIG=/work/config -DSHIELD=imperial44_right

# Publish the pair only after both builds succeed.
cp "build/$profile/left/zephyr/zmk.uf2" "/output/imperial44_left${suffix}-ergohaven-zmk.uf2"
cp "build/$profile/right/zephyr/zmk.uf2" /output/imperial44_right-ergohaven-zmk.uf2
echo 'Both UF2 files are in firmware-local/.'
CONTAINER
