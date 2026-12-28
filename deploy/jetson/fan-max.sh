#!/usr/bin/env bash
# Çırak: Jetson fanını kalıcı olarak tam hızda (PWM 255) çalıştırır.
# Çekirdekteki tj-thermal bölgesinin step_wise yöneticisi fanı ~%35'te tutuyor ve
# kullanıcı ayarlarını geri yazıyor. Bu betik o bölgeyi user_space'e alıp PWM'i 255 yapar.
# Kritik sıcaklıkta kapanma (104.5°C) çekirdekte olduğu için etkilenmez.
# Kullanım:  sudo bash deploy/jetson/fan-max.sh        Geri almak: sudo bash deploy/jetson/fan-max.sh --remove
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "sudo ile çalıştırın"; exit 1; }
UNIT=/etc/systemd/system/cirak-fan-max.service
BIN=/usr/local/sbin/cirak-fan-max
if [ "${1:-}" = "--remove" ]; then
  systemctl disable --now cirak-fan-max.service 2>/dev/null || true
  rm -f "$UNIT" "$BIN"; systemctl daemon-reload
  for z in /sys/class/thermal/thermal_zone*; do [ "$(cat $z/type)" = tj-thermal ] && echo step_wise > $z/policy; done
  echo "Kaldırıldı; fan tekrar otomatik."; exit 0
fi
cat > "$BIN" <<'S'
#!/usr/bin/env bash
for z in /sys/class/thermal/thermal_zone*; do
  [ "$(cat $z/type)" = tj-thermal ] && echo user_space > $z/policy
done
for p in /sys/devices/platform/pwm-fan/hwmon/hwmon*/pwm1; do echo 255 > "$p"; done
S
chmod 755 "$BIN"
cat > "$UNIT" <<U
[Unit]
Description=Çırak - Jetson fan tam hız
After=multi-user.target nvfancontrol.service jtop.service
[Service]
Type=oneshot
ExecStart=$BIN
RemainAfterExit=yes
[Install]
WantedBy=multi-user.target
U
systemctl daemon-reload
systemctl enable --now cirak-fan-max.service
sleep 3
echo "PWM: $(cat /sys/devices/platform/pwm-fan/hwmon/hwmon*/pwm1)  RPM: $(cat /sys/class/hwmon/hwmon*/rpm 2>/dev/null | head -1)"
