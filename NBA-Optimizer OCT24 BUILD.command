#!/bin/bash
# Double-click this to open the NBA tool EXACTLY as it stood on Oct 24
# (commit 12a8ecf, nothing changed). It opens at http://127.0.0.1:8024/ so the
# current tool (NBA-Optimizer.command, port 8020) can be open at the same time.
# Close the Terminal window (or press Ctrl+C) to stop it.

cd "$HOME/dfs-proxy-oct24/nba" || { echo "Can't find the Oct 24 copy at ~/dfs-proxy-oct24/nba."; read -r; exit 1; }

PY=""
for c in python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info[:2]>=(3,8) else 1)' >/dev/null 2>&1; then
    PY="$c"; break
  fi
done
[ -z "$PY" ] && { echo "Python 3 not found."; read -r; exit 1; }

echo "  Launching the Oct 24 NBA tool…  (this window can be minimized)"
PORT=8024 exec "$PY" app.py
