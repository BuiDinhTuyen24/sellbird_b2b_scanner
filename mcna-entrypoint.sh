#!/bin/sh
set -eu

mkdir -p /app/data

# Persistent disk được mount lúc runtime nên cần xử lý quyền tại đây.
chown -R app:app /app/data

exec gosu app "$@"