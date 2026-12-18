#!/bin/sh
# Copy STUDIO_PROXY_KEY into a config file. MausBot does not read .env for an engine.
set -eu
dest=${1:?config path}
key=${STUDIO_PROXY_KEY:?}
umask 077
python3 - "$dest" "$key" << 'PY'
import json, sys
dest, key = sys.argv[1], sys.argv[2]
try:
    body = json.load(open(dest))
except FileNotFoundError:
    body = {}
body.setdefault("instances", {}).setdefault("studio-hands", {})["environment"] = {"STUDIO_PROXY_KEY": key}
json.dump(body, open(dest, "w"))
PY
chmod 600 "$dest"
