#!/bin/sh
# Rebuilds YOUR copy of the app: build-mac/PYX.app (the one in your Dock).
# It opens this project's discs/ folder directly, so edits land in the project.
# (Shareable zips for other people come from tools/package.sh instead.)
set -e
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
if pgrep -f "build-mac/PYX.app/Contents/MacOS/PYX" > /dev/null; then
    echo "PYX is running - quit it (save first!) and run this again."
    exit 1
fi
cmake -S . -B build-mac -DCMAKE_BUILD_TYPE=Release -DPYX_BUNDLE=ON -DPYX_UNIVERSAL=OFF \
      -DCMAKE_OSX_ARCHITECTURES="$(uname -m)" -DPYX_DEV_DISCS="$ROOT/discs" -Wno-dev > /dev/null
cmake --build build-mac -j8 > /dev/null
codesign --force --deep --sign - build-mac/PYX.app 2> /dev/null
touch build-mac/PYX.app  # so macOS notices a changed icon
echo "updated build-mac/PYX.app (opens the first disc in $ROOT/discs)"
