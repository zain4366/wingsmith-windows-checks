#!/usr/bin/env bash
# fetch.sh: the private source at the commit of source.txt into the folder src. KEY = the read-only key, from the environment only; it is not kept in src.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); ref=$(tr -d '[:space:]' < "$here/source.txt")
[ -n "${KEY:-}" ] || { echo 'the secret WINGSMITH_READ_TOKEN is empty'; exit 1; }
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraheader GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $(printf 'x-access-token:%s' "$KEY" | base64 -w0)"
git init -q -b main src; cd src
for i in 1 2 3; do git fetch -q --depth 1 https://github.com/zain4366/Flexfoil_upgrade "$ref" && break; [ $i = 3 ] && exit 1; sleep 10; done
git checkout -q FETCH_HEAD; echo "source: ${ref:0:8}, $(git ls-files | wc -l) files"
