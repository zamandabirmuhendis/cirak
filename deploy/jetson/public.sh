#!/usr/bin/env bash
# Çırak'a evin dışından, telefona hiçbir şey kurmadan HTTPS bir adresle ulaşmayı açar.
#
#   deploy/jetson/public.sh tailscale     Tailscale Funnel: https://<jetson>.<tailnet>.ts.net:8443  (ücretsiz, alan adı gerekmez)
#   deploy/jetson/public.sh cloudflare    Cloudflare Tunnel: kendi alan adınla, ör. https://cirak.ornek.com
#   deploy/jetson/public.sh off           internete açıklığı kapatır
#
# Güvenlik: adres internete açılmadan önce eşleştirme (jeton) zorunlu hale getirilir. Jetonu olmayan hiçbir
# cihaz Çırak'ı kullanamaz; jeton tanımlı değilse sunucu internetten gelen her isteği zaten reddeder.
set -euo pipefail
SERVER="$(cd "$(dirname "$0")/../../server" && pwd)"
PY="${PY:-$SERVER/.venv/bin/python}"
PORT=8100
mode="${1:-}"

set_remote() {  # config.yaml > server.remote_url
  "$PY" - "$1" <<'PYEOF'
import sys, yaml
from pathlib import Path
p = Path("config.yaml"); c = yaml.safe_load(p.read_text(encoding="utf-8"))
c.setdefault("server", {})["remote_url"] = sys.argv[1]
p.write_text(yaml.safe_dump(c, allow_unicode=True, sort_keys=False), encoding="utf-8")
PYEOF
}
has_tokens() { "$PY" -c 'import yaml,sys; c=yaml.safe_load(open("config.yaml")); sys.exit(0 if (c.get("server") or {}).get("tokens") else 1)'; }

cd "$SERVER"
case "$mode" in
  tailscale)
    command -v tailscale >/dev/null || { echo "Önce Tailscale'i kur: https://tailscale.com/download/linux"; exit 1; }
    host=$(tailscale status --json | "$PY" -c 'import sys,json; print(json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))')
    url="https://$host:8443"
    ;;
  cloudflare)
    command -v cloudflared >/dev/null || { echo "Önce cloudflared kur: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/"; exit 1; }
    read -rp "Çırak için alan adı (ör. cirak.ornek.com): " host
    url="https://$host"
    ;;
  off)
    command -v tailscale >/dev/null && tailscale funnel --https=8443 off 2>/dev/null || true
    systemctl --user disable --now cirak-tunnel 2>/dev/null || true
    set_remote ""; systemctl --user restart cirak
    echo "Çırak artık sadece ev ağından erişilebilir."; exit 0
    ;;
  *) sed -n 2,10p "$0"; exit 1 ;;
esac

if ! has_tokens; then
  echo "▸ Eşleştirme açılıyor. Bundan sonra her cihaz bir kez eşleştirme bağlantısıyla bağlanır."
  "$PY" -m cirak.pair --url "$url"
fi

if [ "$mode" = tailscale ]; then
  tailscale funnel --bg --https=8443 "http://127.0.0.1:$PORT"
else
  cloudflared tunnel login
  cloudflared tunnel create cirak || true
  cloudflared tunnel route dns cirak "$host"
  mkdir -p ~/.config/systemd/user
  cat > ~/.config/systemd/user/cirak-tunnel.service <<UNIT
[Unit]
Description=Çırak Cloudflare Tunnel
After=network-online.target

[Service]
ExecStart=$(command -v cloudflared) tunnel run --url http://127.0.0.1:$PORT cirak
Restart=on-failure

[Install]
WantedBy=default.target
UNIT
  systemctl --user daemon-reload && systemctl --user enable --now cirak-tunnel
fi

set_remote "$url"
systemctl --user restart cirak
cat <<DONE

Çırak internetten erişilebilir: $url
Yeni bir cihaz eklemek için:  $PY -m cirak.pair --url $url
Telefonda bağlantıyı aç, sonra Paylaş › Ana Ekrana Ekle. HTTPS olduğu için mikrofon da çalışır.
Kapatmak için:  $0 off
DONE
