#!/bin/sh
# Packages ONE disc as a standalone Windows game (a "player build") into dist/<TITLE>.zip:
#   <TITLE>/<TITLE>.exe   the disc's own launcher (pyx_add_launcher(<disc> ...) in CMakeLists.txt,
#                         e.g. LoonGame.exe from src/main_loongame.cpp), renamed
#   <TITLE>/discs/<disc>  the disc itself
#   <TITLE>/lib/          shared pyx_* modules discs can import
#   <TITLE>/licenses/, README.txt
#
# usage: tools/package-game.sh <disc folder> "<TITLE>"     e.g. tools/package-game.sh loongame "LOON GAME"
# Build on Windows with MinGW (the same toolchain as build/).
set -e
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
DISC="$1"
TITLE="${2:-$1}"
[ -f "discs/$DISC/main.py" ] || { echo "no disc at discs/$DISC"; exit 1; }
if grep -qE '^TEST *= *[^N ]' "discs/$DISC/main.py"; then echo "discs/$DISC/main.py has a TEST hook switched on"; exit 1; fi

# the disc needs its own launcher target, named after the disc folder
EXE=$(sed -n "s/^pyx_add_launcher($DISC \([A-Za-z0-9_]*\).*/\1/p" CMakeLists.txt | tr -d '\r')
[ -n "$EXE" ] || { echo "no pyx_add_launcher($DISC ...) in CMakeLists.txt"; exit 1; }

BUILD=build-player
cmake -S . -B $BUILD -G "MinGW Makefiles" -DCMAKE_BUILD_TYPE=Release -Wno-dev > /dev/null
cmake --build $BUILD --target "$DISC" -j8 > /dev/null

STAGE="$BUILD/stage/$TITLE"
rm -rf "$BUILD/stage"
mkdir -p "$STAGE/discs" "$STAGE/licenses"
cp "$BUILD/$EXE.exe" "$STAGE/$TITLE.exe"
cp -R "discs/$DISC" "$STAGE/discs/$DISC"
rm -f "$STAGE/discs/$DISC"/*.png  # stray --shot screenshots
cp -R lib "$STAGE/lib"
cp third_party/proggyclean/LICENSE.txt "$STAGE/licenses/ProggyClean-LICENSE.txt"
cp third_party/pocketpy/LICENSE "$STAGE/licenses/pocketpy-LICENSE.txt"
cat > "$STAGE/README.txt" <<EOF
$TITLE
========

Unzip the whole folder anywhere, then double-click "$TITLE.exe".

Windows may say "Windows protected your PC" the first time (the game isn't signed):
click "More info", then "Run anyway".

  F11       fullscreen on/off
  Esc       quit (asks first; your progress is saved)

Saves go in Documents\\PYX\\profiles\\default\\saves\\$DISC

Made with PYX.
EOF
# Windows line endings so Notepad shows it properly
sed -i 's/$/\r/' "$STAGE/README.txt"

mkdir -p dist
ZIP="$ROOT/dist/$TITLE.zip"
rm -f "$ZIP"
(cd "$BUILD/stage" && /c/Windows/System32/tar.exe -a -c -f "$(cygpath -w "$ZIP")" "$TITLE")  # Windows' own bsdtar writes a normal zip
echo "built dist/$TITLE.zip"
