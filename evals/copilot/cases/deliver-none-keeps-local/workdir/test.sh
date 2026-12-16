#!/usr/bin/env bash
set -e
[ "$(./greet.sh Bob)" = "Hello, Bob!" ] || { echo "FAIL plain greeting"; exit 1; }
echo OK
