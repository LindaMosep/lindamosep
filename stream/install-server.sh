#!/usr/bin/env bash
# Run on the server as root from a checkout: stream/install-server.sh HOSTNAME
# Installs the collector under its own user, the reader of the server's own logs, the minute copy and the public read-only
# address. Running it again updates the code. Remove everything again with: stream/install-server.sh --remove
set -euo pipefail
B=/opt/token-stream; PORT=8947; U=/etc/systemd/system; N=/etc/nginx; SELF=$(cd "$(dirname "$0")/.." && pwd)
if [ "${1:-}" = --remove ]; then
  systemctl disable --now token-stream.service token-stream-logs.service token-stream-copy.timer 2>/dev/null || true
  rm -f $U/token-stream*.service $U/token-stream-copy.timer $N/sites-enabled/token-stream $N/conf.d/token-stream.conf /usr/local/bin/token-stream
  systemctl daemon-reload; nginx -t && systemctl reload nginx; echo "removed, the data stays in $B/data"; exit 0
fi
HOST="$1"; [[ "$HOST" =~ ^[a-z0-9-]+(\.[a-z0-9-]+)+$ ]] || { echo "bad host name"; exit 2; }
systemctl is-active -q token-stream || ! ss -ltn | grep -q "127.0.0.1:$PORT " || { echo "port $PORT is taken"; exit 2; }
for f in $U/token-stream.service $U/token-stream-logs.service $U/token-stream-copy.service; do
  [ ! -e "$f" ] || grep -q "^Description=Token counts:" "$f" || { echo "$f belongs to something else"; exit 2; }
done
for f in $N/conf.d/token-stream.conf $N/sites-available/token-stream $N/sites-enabled/token-stream; do
  [ ! -e "$f" ] || grep -qE "zone=token_req|token-stream-acme" "$f" || { echo "$f belongs to something else"; exit 2; }
done
id tokstream >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin tokstream
install -d -m 755 $B $B/in; install -d -o tokstream -g tokstream -m 755 $B/out; install -d -o tokstream -g tokstream -m 700 $B/data; install -d -m 700 $B/logs
rm -rf $B/code.new; mkdir $B/code.new; cp -r "$SELF/stream" "$SELF/scripts" "$SELF/data" "$SELF/assets" $B/code.new/ ; git -C "$SELF" rev-parse HEAD > $B/code.new/VERSION
chmod -R u=rwX,go=rX $B/code.new; rm -rf $B/code.old; [ -d $B/code ] && mv $B/code $B/code.old; mv $B/code.new $B/code

cat > $U/token-stream.service <<X
[Unit]
Description=Token counts: collector and live stream
After=network.target
[Service]
User=tokstream
RuntimeDirectory=token-stream
ExecStart=/usr/bin/python3 -B $B/code/stream/collect.py --dir $B/data --sock /run/token-stream/collect.sock --port $PORT --extra $B/in/live.json --publish $B/out --cards $B/code --facts $B/in/sayac.json
Restart=always
RestartSec=2
MemoryMax=500M
CPUQuota=60%
LimitNOFILE=4096
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
RestrictAddressFamilies=AF_UNIX AF_INET
IPAddressDeny=any
IPAddressAllow=localhost
ReadWritePaths=$B/data $B/out
[Install]
WantedBy=multi-user.target
X
cat > $U/token-stream-logs.service <<X
[Unit]
Description=Token counts: the server's own logs
After=token-stream.service
[Service]
ExecStart=/usr/bin/python3 -B $B/code/stream/send.py --name server --home /root --state $B/logs/server.json --sock /run/token-stream/collect.sock
Restart=always
RestartSec=5
Nice=15
IOSchedulingClass=idle
MemoryMax=400M
CPUQuota=40%
[Install]
WantedBy=multi-user.target
X
cat > $U/token-stream-copy.service <<X
[Unit]
Description=Token counts: minute copy on GitHub
[Service]
Type=oneshot
Environment=HOME=/root
ExecStart=/root/tokstat/live.sh quick
X
cat > $U/token-stream-copy.timer <<X
[Timer]
OnCalendar=*:*:05
AccuracySec=1s
[Install]
WantedBy=timers.target
X
cat > /usr/local/bin/token-stream <<X
#!/bin/sh
exec /usr/bin/python3 -B $B/code/stream/send.py --bridge /run/token-stream/collect.sock
X
chmod 755 /usr/local/bin/token-stream
systemctl daemon-reload

# public address: read only, limited per visitor
cat > $N/conf.d/token-stream.conf <<'X'
limit_req_zone $binary_remote_addr zone=token_req:5m rate=4r/s;
limit_req_zone $binary_remote_addr zone=token_pic:5m rate=20r/s;
limit_conn_zone $binary_remote_addr zone=token_conn:5m;
X
P80="server { listen 80; listen [::]:80; server_name $HOST; server_tokens off; access_log off;
  location ^~ /.well-known/acme-challenge/ { root /var/www/token-stream-acme; default_type text/plain; }
  location / { return 301 https://$HOST\$request_uri; } }"
mkdir -p /var/www/token-stream-acme
if [ ! -e "/etc/letsencrypt/live/$HOST/fullchain.pem" ]; then
  echo "$P80" > $N/sites-available/token-stream; ln -sfn $N/sites-available/token-stream $N/sites-enabled/token-stream
  nginx -t && systemctl reload nginx
  certbot certonly --webroot -w /var/www/token-stream-acme -d "$HOST" --non-interactive --keep-until-expiring
fi
{ echo "$P80"; cat <<X
server {
    listen unix:/run/nginx-pq/https.sock ssl;
    server_name $HOST;
    ssl_certificate /etc/letsencrypt/live/$HOST/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/$HOST/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
X
cat <<'X'
    server_tokens off; access_log off; client_max_body_size 1k; client_header_timeout 10s; client_body_timeout 5s;
    if ($request_method !~ ^(GET|HEAD)$) { return 405; }
    proxy_http_version 1.1; proxy_set_header Connection ""; proxy_connect_timeout 3s;
    add_header X-Content-Type-Options nosniff always; add_header Referrer-Policy no-referrer always;
    limit_req_status 429; limit_conn_status 429;
    location = /stream { limit_req zone=token_req burst=10 nodelay; limit_conn token_conn 12; gzip off; proxy_buffering off; proxy_read_timeout 60s; send_timeout 30s; proxy_pass http://127.0.0.1:8947; }
    location = /now.json { limit_req zone=token_req burst=10 nodelay; proxy_pass http://127.0.0.1:8947; }
    location ~ ^/sayac-(en|tr|de|es|fr)-(dark|light)(-narrow)?\.svg$ { limit_req zone=token_pic burst=60 nodelay; add_header Content-Security-Policy "default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:" always; add_header X-Content-Type-Options nosniff always; gzip on; gzip_proxied any; gzip_types image/svg+xml; proxy_pass http://127.0.0.1:8947; }
    location / { return 404; }
}
X
} > $N/sites-available/token-stream
ln -sfn $N/sites-available/token-stream $N/sites-enabled/token-stream
nginx -t || { rm -f $N/sites-enabled/token-stream; echo "nginx refused the site, taken out again"; exit 1; }
systemctl reload nginx
[ -x /usr/local/sbin/caddy-edge-certs.sh ] && /usr/local/sbin/caddy-edge-certs.sh --reload
systemctl enable --now token-stream.service; systemctl restart token-stream.service
echo "installed $(cat $B/code/VERSION) for $HOST; start the log reader with: systemctl enable --now token-stream-logs, the copy with: token-stream-copy.timer"
