#!/usr/bin/env bash
# Çırak — Jetson (Orin Nano 8 GB, JetPack 6) için tek komutluk kurulum.
#
#   git clone https://github.com/zamandabirmuhendis/cirak ~/cirak && ~/cirak/deploy/jetson/install.sh
#
# Yaptıkları (kullanıcı hesabında; yalnız eksik apt paketleri ve oturum ayarı için sudo sorar):
#   1) llama.cpp ve whisper.cpp'yi CUDA ile derler          → ~/.local/share/cirak/
#   2) Dil modelini, Whisper'ı ve Piper sesini indirir      → ~/.local/share/cirak/models (yaklaşık 2,8 GB)
#   3) Python ortamını kurar                                → server/.venv
#   4) Üç systemd kullanıcı servisi kurar: cirak-llm (:8000), cirak-stt (:8300), cirak (:8100)
#   5) Bir eşleştirme jetonu üretip telefon/Mac bağlantısını yazdırır
# Tekrar çalıştırmak güvenlidir: var olanı atlar.
#
# Kendi modelin:  CIRAK_GGUF=/yol/model.gguf deploy/jetson/install.sh
# Listedeki başka bir model:  CIRAK_BEYIN=<id> deploy/jetson/install.sh   (liste: server/cirak/modeller.json)
set -euo pipefail
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
DATA="${CIRAK_DATA:-$HOME/.local/share/cirak}"
MODELS="$DATA/models"
CONF="$HOME/.config/cirak"
JOBS="${JOBS:-4}"
WHISPER_SIZE="${WHISPER_SIZE:-small-q5_1}"      # small-q5_1 (~190 MB, hızlı) | large-v3-turbo-q5_0 (~575 MB, daha doğru)
PIPER_VOICE="${PIPER_VOICE:-tr/tr_TR/dfki/medium/tr_TR-dfki-medium}"
PIPER_ONNX="$MODELS/piper/$(basename "$PIPER_VOICE").onnx"

say() { printf '\n\033[1;36m▸ %s\033[0m\n' "$*"; }
mkdir -p "$DATA" "$MODELS" "$CONF" "$HOME/.config/systemd/user"

say "Sistem paketleri"
need=(); for p in git cmake build-essential python3-venv ffmpeg curl qrencode; do dpkg -s "$p" >/dev/null 2>&1 || need+=("$p"); done
if [ ${#need[@]} -gt 0 ]; then echo "Eksik: ${need[*]}"; sudo apt-get update && sudo apt-get install -y "${need[@]}"; fi
export PATH=/usr/local/cuda/bin:$PATH CUDACXX=/usr/local/cuda/bin/nvcc

build() {  # build <ad> <git url> <hedefler...>
  local name=$1 url=$2; shift 2
  local dir="$DATA/$name"
  [ -d "$dir" ] || git clone --depth 1 "$url" "$dir"
  if [ ! -x "$dir/build/bin/$1" ]; then
    say "$name derleniyor (CUDA, 15–40 dk sürebilir)"
    cmake -S "$dir" -B "$dir/build" -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=87 -DCMAKE_BUILD_TYPE=Release >/dev/null
    cmake --build "$dir/build" -j"$JOBS" --target "$@"
  fi
}
build llama.cpp https://github.com/ggml-org/llama.cpp.git llama-server
build whisper.cpp https://github.com/ggml-org/whisper.cpp.git whisper-server

say "Modeller"
fetch() {  # fetch <adres> <dosya> [sha256]: önce .part adıyla iner, özeti tutarsa gerçek adını alır
  [ -s "$2" ] && return 0
  echo "indiriliyor: $(basename "$2")"
  curl -fL --retry 3 -o "$2.part" "$1" || { echo "İndirilemedi: $1"; exit 1; }
  if [ -n "${3:-}" ]; then
    echo "$3  $2.part" | sha256sum -c --quiet || { echo "$(basename "$2") eksik ya da bozuk indi, betiği yeniden çalıştır."; exit 1; }
  fi
  mv "$2.part" "$2"
}
MODEL_AD="" MODEL_YAPAN="" MODEL_INCE=""
if [ -n "${CIRAK_GGUF:-}" ]; then
  LLM_FILE=$(basename "$CIRAK_GGUF"); [ -e "$MODELS/$LLM_FILE" ] || ln -s "$(readlink -f "$CIRAK_GGUF")" "$MODELS/$LLM_FILE"
else  # adres, özet ve künye bilgisayar sürümüyle aynı listeden gelir
  { read -r LLM_URL; read -r LLM_FILE; read -r LLM_SHA; read -r MODEL_AD; read -r MODEL_YAPAN; read -r MODEL_INCE; } < <(python3 - "$REPO/server/cirak/modeller.json" "${CIRAK_BEYIN:-}" <<'PY'
import json, sys
liste = json.load(open(sys.argv[1], encoding="utf-8"))["beyinler"]
b = next((x for x in liste if x["id"] == sys.argv[2]), None) if sys.argv[2] else liste[0]
if not b:
    sys.exit(f"bilinmeyen model: {sys.argv[2]}; olanlar: " + ", ".join(x["id"] for x in liste))
print(b["url"], b["dosya"], b["sha256"], b["temel_model"], b["temel_yapan"], b.get("ince_ayar", ""), sep="\n")
PY
  ) || exit 1
  fetch "$LLM_URL" "$MODELS/$LLM_FILE" "$LLM_SHA"
fi
fetch "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-$WHISPER_SIZE.bin" "$MODELS/ggml-$WHISPER_SIZE.bin"
mkdir -p "$MODELS/piper"
fetch "https://huggingface.co/rhasspy/piper-voices/resolve/main/$PIPER_VOICE.onnx" "$PIPER_ONNX"
fetch "https://huggingface.co/rhasspy/piper-voices/resolve/main/$PIPER_VOICE.onnx.json" "$PIPER_ONNX.json"

say "Python ortamı"
cd "$REPO/server"
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
.venv/bin/pip install -q "piper-tts>=1.3,<2"   # sesli okuma; GPL-3.0, Çırak'ın parçası değil, ayrı paket
.venv/bin/python - "$PIPER_ONNX" "$MODEL_AD" "$MODEL_YAPAN" "$MODEL_INCE" <<'PY'
import sys
from pathlib import Path
import yaml
p, (piper, ad, yapan, ince) = Path("config.yaml"), sys.argv[1:]
yeni = not p.exists()
c = yaml.safe_load((Path("config.example.yaml") if yeni else p).read_text(encoding="utf-8")) or {}
if yeni:
    c.setdefault("tts", {}).update(piper_model=piper, default_voice="piper")
if yeni or ad:
    c.setdefault("assistant", {}).update(base_model=ad, base_model_by=yapan, developer=ince)  # "seni kim geliştirdi?"
p.write_text(yaml.safe_dump(c, allow_unicode=True, sort_keys=False), encoding="utf-8")
PY

say "Servisler"
cat > "$CONF/cirak.env" <<ENV
CIRAK_MODEL=$MODELS/$LLM_FILE
LLM_EXTRA=
WHISPER_MODEL=$MODELS/ggml-$WHISPER_SIZE.bin
WHISPER_EXTRA=
LLM_HOST=127.0.0.1
ENV
for u in cirak-llm cirak-stt cirak; do
  sed "s#%h/cirak/#$REPO/#g" "$REPO/deploy/jetson/systemd/$u.service" > "$HOME/.config/systemd/user/$u.service"
done
systemctl --user daemon-reload
systemctl --user enable --now cirak-llm cirak-stt cirak
loginctl show-user "$USER" -p Linger | grep -q yes || { echo "Oturum kapalıyken de çalışsın diye:"; sudo loginctl enable-linger "$USER"; }

say "Eşleştirme"
IP=$(hostname -I | awk '{print $1}')
if .venv/bin/python -c 'import sys, yaml; sys.exit(not (yaml.safe_load(open("config.yaml")).get("server") or {}).get("tokens"))'; then echo "config.yaml'da zaten jeton var; yenisi için: .venv/bin/python -m cirak.pair --url http://$IP:8100"
else .venv/bin/python -m cirak.pair --url "http://$IP:8100"; systemctl --user restart cirak; fi  # jeton yeniden başlayınca geçerli olur

cat <<DONE

Çırak kuruldu.  Arayüz: http://$IP:8100   (ilk açılışta model ~1 dk yüklenir)
  Durum:    systemctl --user status cirak cirak-llm cirak-stt
  Kayıtlar: journalctl --user -u cirak -f
  Ayarlar:  $REPO/server/config.yaml (makine); adın, cihazlar ve sahneler uygulamanın içinde
Telefonda mikrofon için HTTPS gerekir:  sudo tailscale serve --bg 8100   (docs/kurulum.md)
DONE
