#!/usr/bin/env bash
set -euo pipefail

IMAGE_NAME="pm-mvp-backend"
CONTAINER_NAME="pm-mvp-backend"

# Load .env from project root if present (does not override existing env vars)
ENV_FILE="$(dirname "$0")/../.env"
if [ -f "$ENV_FILE" ]; then
  set -a; source "$ENV_FILE"; set +a
fi

API_KEY="${OPENROUTER_API_KEY:-}"

docker build -t "$IMAGE_NAME" --build-arg "OPENROUTER_API_KEY=$API_KEY" .
docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
docker run --name "$CONTAINER_NAME" -p 8000:8000 -e "OPENROUTER_API_KEY=$API_KEY" "$IMAGE_NAME"

