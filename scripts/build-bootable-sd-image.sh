#!/usr/bin/env bash
# Compatibility alias: all new images must be preinstalled, not first-boot network installers.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
exec bash "$HERE/build-preinstalled-sd-image.sh" "$@"
