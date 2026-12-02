#!/bin/sh
# Builds shareable PYX releases into dist/:
#   dist/PYX-mac.zip      PYX/PYX.app (Apple Silicon + Intel, example discs inside) + PYX/PYX Guide.md
#   dist/PYX-windows.zip  PYX/PYX.exe + PYX/discs/ + PYX/PYX Guide.md   (needs: brew install mingw-w64)
#
# usage: tools/package.sh [mac|windows|all]   (default: all)
set -e
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
WHAT="${1:-all}"
mkdir -p dist

if [ "$WHAT" = "mac" ] || [ "$WHAT" = "all" ]; then
    echo "== macOS =="
    cmake -S . -B build-release-mac -DCMAKE_BUILD_TYPE=Release -DPYX_BUNDLE=ON -DPYX_UNIVERSAL=ON -Wno-dev > /dev/null
    cmake --build build-release-mac -j8 > /dev/null
    rm -rf build-release-mac/PYX.app/Contents/Resources/discs build-release-mac/PYX.app/Contents/Resources/carts  # (carts = old name)
    mkdir -p build-release-mac/PYX.app/Contents/Resources
    cp -R discs build-release-mac/PYX.app/Contents/Resources/discs   # fresh copy of the example discs
    codesign --force --deep --sign - build-release-mac/PYX.app   # ad-hoc signature (required on Apple Silicon)
    rm -rf build-release-mac/stage dist/PYX-mac.zip
    mkdir -p build-release-mac/stage/PYX
    cp -R build-release-mac/PYX.app build-release-mac/stage/PYX/
    cp docs/GUIDE.md "build-release-mac/stage/PYX/PYX Guide.md"
    mkdir -p build-release-mac/stage/PYX/licenses
    cp third_party/proggyclean/LICENSE.txt build-release-mac/stage/PYX/licenses/ProggyClean-LICENSE.txt
    cp third_party/pocketpy/LICENSE build-release-mac/stage/PYX/licenses/pocketpy-LICENSE.txt
    (cd build-release-mac/stage && ditto -c -k --norsrc --keepParent PYX "$ROOT/dist/PYX-mac.zip")
    echo "built dist/PYX-mac.zip"
fi

if [ "$WHAT" = "windows" ] || [ "$WHAT" = "all" ]; then
    echo "== Windows =="
    cmake -S . -B build-win -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE="$ROOT/cmake/mingw-w64.cmake" -Wno-dev > /dev/null
    cmake --build build-win -j8 > /dev/null
    rm -rf build-win/stage
    mkdir -p build-win/stage/PYX
    cp build-win/PYX.exe build-win/stage/PYX/
    cp -R discs build-win/stage/PYX/discs
    cp docs/GUIDE.md "build-win/stage/PYX/PYX Guide.md"
    mkdir -p build-win/stage/PYX/licenses
    cp third_party/proggyclean/LICENSE.txt build-win/stage/PYX/licenses/ProggyClean-LICENSE.txt
    cp third_party/pocketpy/LICENSE build-win/stage/PYX/licenses/pocketpy-LICENSE.txt
    rm -f dist/PYX-windows.zip
    (cd build-win/stage && zip -qr "$ROOT/dist/PYX-windows.zip" PYX)
    echo "built dist/PYX-windows.zip"
fi
