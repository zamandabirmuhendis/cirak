#!/usr/bin/env bash
# Çırak.app'i derler. Xcode gerekmez, Command Line Tools yeter (xcode-select --install).
#   ./build.sh            → build/Çırak.app
#   ./build.sh --zip      → ayrıca build/Cirak-<sürüm>-macOS.zip
#   ./build.sh --release  → ayrıca "Uygulamalar'a sürükle" ekranlı build/Cirak-<sürüm>.dmg (pip install dmgbuild)
#   PAKET=<klasör>        → deploy/paket/topla.py'nin hazırladığı Python ve sunucuyu uygulamanın içine koyar; kullanıcı Python kurmaz
set -euo pipefail
cd "$(dirname "$0")"
VERSION="${VERSION:-$(sed -n 's/^__version__ = "\(.*\)"/\1/p' ../../server/cirak/__init__.py)}"
APP="build/Çırak.app"; ICERIK="$APP/Contents"; ONBELLEK="${TMPDIR:-/tmp}/cirak-swift"
mkdir -p "$ICERIK/MacOS" "$ICERIK/Resources"
sed "s/__VERSION__/$VERSION/g" Info.plist > "$ICERIK/Info.plist"
[ -z "${PAKET:-}" ] || MIMARILER=arm64   # paketteki Python Apple M serisi içindir
MIMARILER="${MIMARILER:-arm64 x86_64}"; ikili=()
for m in $MIMARILER; do
  mkdir -p "$ONBELLEK/$m"
  swiftc -O -target "$m-apple-macosx13.0" -module-cache-path "$ONBELLEK" -o "$ONBELLEK/$m/Cirak" Sources/*.swift
  ikili+=("$ONBELLEK/$m/Cirak")
done
lipo -create "${ikili[@]}" -output "$ICERIK/MacOS/Cirak"
rsync -a --delete --exclude '.*' ../web/ "$ICERIK/Resources/web/"
SIMGE="$ONBELLEK/Cirak.iconset"; mkdir -p "$SIMGE"
for s in 16 32 128 256; do
  sips -z $s $s ../web/icons/icon-512.png --out "$SIMGE/icon_${s}x${s}.png" >/dev/null
  sips -z $((s * 2)) $((s * 2)) ../web/icons/icon-512.png --out "$SIMGE/icon_${s}x${s}@2x.png" >/dev/null
done
cp ../web/icons/icon-512.png "$SIMGE/icon_512x512.png"
iconutil -c icns "$SIMGE" -o "$ICERIK/Resources/Cirak.icns"
if [ -n "${PAKET:-}" ]; then
  rsync -a --delete "$PAKET/" "$ICERIK/Resources/sunucu/"
  # her kitaplık ayrı imzalanır; --deep, Resources altındakileri atlar ve macOS imzasız kitaplığı açmaz
  find "$ICERIK/Resources/sunucu" -type f \( -name '*.so' -o -name '*.dylib' -o -perm -u+x \) -print0 | while IFS= read -r -d '' f; do
    if file -b "$f" | grep -q Mach-O; then codesign --force --sign - "$f" 2>/dev/null; fi
  done
elif [ -d "$ICERIK/Resources/sunucu" ]; then
  echo "$APP içinde önceki paketten kalan sunucu var; küçük sürüm için build/ klasörünü boşalt."; exit 1
fi
codesign --force --deep --sign - "$APP"   # yerel imza: mikrofon ve bildirim izni için gerekir. Apple onayı değildir.
echo "Hazır: $APP ($VERSION)"
case "${1:-}" in --zip | --release) ditto -c -k --keepParent "$APP" "build/Cirak-$VERSION-macOS.zip"; echo "Zip: build/Cirak-$VERSION-macOS.zip" ;; esac
if [ "${1:-}" = --release ]; then
  DMG="build/Cirak-$VERSION.dmg"
  [ ! -e "$DMG" ] || { echo "$DMG zaten var; önce onu kaldır."; exit 1; }
  "${PYTHON:-python3}" -m dmgbuild -s dmg/settings.py -D app="$APP" "Çırak" "$DMG"
  echo "Disk görüntüsü: $DMG"
fi
