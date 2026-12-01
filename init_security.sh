#!/usr/bin/env bash
set -euo pipefail

DOMAIN="${1:-mirrorhaven.tech}"

if [ ! -f .env ]; then
    echo "Error: .env file not found. Copy .env.example to .env and fill in credentials first."
    exit 1
fi

set -a
source .env
set +a

mkdir -p backend/mosquitto/config backend/mosquitto/certs
mkdir -p "backend/nginx/certs/live/${DOMAIN}" backend/nginx/www

echo "[1/3] Generating hashed Mosquitto password file..."
touch backend/mosquitto/config/passwd
docker run --rm \
    -e MQTT_USERNAME \
    -e MQTT_PASSWORD \
    -e PI_MQTT_USERNAME \
    -e PI_MQTT_PASSWORD \
    -v "$(pwd)/backend/mosquitto/config:/mosquitto/config" \
    eclipse-mosquitto:2 \
    sh -c 'mosquitto_passwd -b -c /mosquitto/config/passwd "$MQTT_USERNAME" "$MQTT_PASSWORD" &&
           mosquitto_passwd -b /mosquitto/config/passwd "$PI_MQTT_USERNAME" "$PI_MQTT_PASSWORD" &&
           chown 1883:1883 /mosquitto/config/passwd &&
           chmod 0600 /mosquitto/config/passwd &&
           chmod 0644 /mosquitto/config/acl'

if [ ! -f backend/mosquitto/certs/server.key ]; then
    echo "[2/3] Generating Mosquitto TLS CA and server certificates (port 8883)..."
    openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
        -subj "/CN=MirrorHaven-MQTT-CA" \
        -keyout backend/mosquitto/certs/ca.key \
        -out backend/mosquitto/certs/ca.crt
    openssl req -nodes -newkey rsa:2048 \
        -subj "/CN=${DOMAIN}" \
        -keyout backend/mosquitto/certs/server.key \
        -out backend/mosquitto/certs/server.csr
    openssl x509 -req -in backend/mosquitto/certs/server.csr \
        -CA backend/mosquitto/certs/ca.crt -CAkey backend/mosquitto/certs/ca.key \
        -CAcreateserial -out backend/mosquitto/certs/server.crt -days 365 \
        -extfile <(printf "subjectAltName=DNS:%s,DNS:www.%s,DNS:localhost,IP:127.0.0.1" "${DOMAIN}" "${DOMAIN}")
    rm -f backend/mosquitto/certs/server.csr backend/mosquitto/certs/ca.srl
    chmod 600 backend/mosquitto/certs/ca.key
    docker run --rm \
        -v "$(pwd)/backend/mosquitto/certs:/mosquitto/certs" \
        eclipse-mosquitto:2 \
        sh -c 'chown 1883:1883 /mosquitto/certs/server.key &&
               chmod 0600 /mosquitto/certs/server.key &&
               chmod 0644 /mosquitto/certs/ca.crt /mosquitto/certs/server.crt'
fi

if [ ! -f "backend/nginx/certs/live/${DOMAIN}/fullchain.pem" ]; then
    echo "[3/3] Creating temporary bootstrap HTTPS cert for Nginx..."
    openssl req -x509 -nodes -newkey rsa:2048 -days 7 \
        -subj "/CN=${DOMAIN}" \
        -keyout "backend/nginx/certs/live/${DOMAIN}/privkey.pem" \
        -out "backend/nginx/certs/live/${DOMAIN}/fullchain.pem"
fi

echo "Security bootstrap complete. You can now run: docker compose up -d --build"
