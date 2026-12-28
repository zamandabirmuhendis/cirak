#!/bin/bash
# Mac: bu dosyaya çift tıkla.
cd "$(dirname "$0")" || exit 1
for p in python3.13 python3.12 python3.11 python3.10 python3; do
  y=$(command -v "$p") || continue
  "$y" -c 'import sys; sys.exit(not (3,10) <= sys.version_info[:2] <= (3,13))' 2>/dev/null && exec "$y" kur.py "$@"
done
echo "Python 3.10–3.13 bulunamadı. https://www.python.org/downloads/ adresinden 3.12 ya da 3.13 sürümünü kur, sonra yeniden çift tıkla."
read -r -p "Kapatmak için Enter'a bas."
