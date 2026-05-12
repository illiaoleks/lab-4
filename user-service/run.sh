#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export APP_PROFILE="${APP_PROFILE:-dev}"
exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8101 --reload
