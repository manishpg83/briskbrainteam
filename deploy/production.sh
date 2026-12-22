#!/usr/bin/env bash
# The only route to production. Keep the release check first.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 .agency/agency.py check release

echo "No production deployment is configured yet." >&2
echo "devops-engineer replaces these lines with this project's deployment." >&2
exit 1
