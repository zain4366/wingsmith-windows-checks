#!/usr/bin/env bash
# pack.sh pack <file> <path>...   and   pack.sh open <file> [folder]: one encrypted archive (AES-256, passphrase = KEY from the environment).
# Artifacts and caches of a public repository can be read by others, so nothing of the app goes there in the clear.
set -euo pipefail
[ -n "${KEY:-}" ] || { echo 'no key'; exit 1; }
how=(openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -pass env:KEY); what=$1; file=$2; shift 2
if [ "$what" = pack ]; then tar -cf - "$@" | gzip -1 | "${how[@]}" -out "$file"; echo "packed: $(( $(wc -c < "$file") / 1000000 )) MB"
else "${how[@]}" -d -in "$file" | gzip -d | tar -xf - -C "${1:-.}"; echo 'opened'; fi
