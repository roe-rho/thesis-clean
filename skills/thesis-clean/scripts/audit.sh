#!/usr/bin/env bash
set -eu
script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
for interpreter in python3 python; do
  if "$interpreter" -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
    exec "$interpreter" "$script_dir/audit.py" "$@"
  fi
done
echo 'The audit requires Python 3.8 or newer.' >&2
exit 2
