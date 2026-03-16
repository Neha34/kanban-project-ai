#!/usr/bin/env bash
set -euo pipefail

CONTAINER_NAME="pm-mvp-backend"

docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true

