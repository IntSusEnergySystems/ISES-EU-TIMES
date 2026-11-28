#!/bin/bash
# The studio's command line (studio/cli.py) with the project's Python environment: ./studio.sh --help
here=$(cd "$(dirname "$0")" && pwd)
export TMPDIR=${TMPDIR:-$here/tmp}
exec "$here/.venv/bin/python" -m studio "$@"
