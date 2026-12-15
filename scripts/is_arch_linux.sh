#!/usr/bin/env bash
# Returns success for Arch or Arch-derived os-release files, without sourcing them.
set -u
file="${1:-/etc/os-release}"
[ -r "$file" ] || exit 1
awk -F= '
    $1 == "ID" || $1 == "ID_LIKE" {
        value = tolower(substr($0, index($0, "=") + 1))
        gsub(/["\047]/, "", value)
        n = split(value, words, /[[:space:]]+/)
        for (i = 1; i <= n; i++) if (words[i] == "arch") found = 1
    }
    END { exit !found }
' "$file"
