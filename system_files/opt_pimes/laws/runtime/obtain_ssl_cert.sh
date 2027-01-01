#!/usr/bin/env bash
# PIMES.ONLINE Automated Let's Encrypt Certificate Provisioning
# To be executed once external DNS A record resolves to public gateway

set -e
echo "=== REQUESTING LETS ENCRYPT CERTIFICATE FOR PIMES.ONLINE ==="
certbot certonly --webroot -w /var/www/certbot \
    -d pimes.online -d www.pimes.online \
    --email pimesproject@gmail.com \
    --agree-tos --non-interactive || {
    echo "[INFO] External DNS/NAT not yet resolving to this server. Keeping bootstrap TLS certificate active."
    exit 0
}

# Link Let's Encrypt certs to Nginx if successfully obtained
if [ -f /etc/letsencrypt/live/pimes.online/fullchain.pem ]; then
    cp /etc/letsencrypt/live/pimes.online/fullchain.pem /etc/ssl/pimes.online/fullchain.pem
    cp /etc/letsencrypt/live/pimes.online/privkey.pem /etc/ssl/pimes.online/privkey.pem
    chmod 600 /etc/ssl/pimes.online/privkey.pem
    systemctl reload nginx
    echo "[SUCCESS] Let's Encrypt TLS Certificate installed & Nginx reloaded."
fi
