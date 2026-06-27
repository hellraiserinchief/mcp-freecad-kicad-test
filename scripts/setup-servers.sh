#!/usr/bin/env bash
# Reproducibly clone the external MCP servers at pinned commits into ./servers/
# (servers/ is gitignored — these are upstream tools, not part of this repo's history.)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVERS="$ROOT/servers"
mkdir -p "$SERVERS"

# name|repo url|pinned commit SHA
PINS=(
  "freecad-mcp|https://github.com/neka-nat/freecad-mcp.git|63acb305573194a011641ab13ccfb391fe95769f"
  "kicad-mcp|https://github.com/lamaalrajih/kicad-mcp.git|98c9ea41cb393393a8bafd157a93e84431e00afb"
)

clone_pinned() {
  local name="$1" url="$2" sha="$3" dst="$SERVERS/$1"
  if [ -d "$dst/.git" ]; then
    echo "==> $name: exists, fetching pin $sha"
    git -C "$dst" fetch --depth 1 origin "$sha" 2>/dev/null || git -C "$dst" fetch origin
  else
    echo "==> $name: cloning"
    git clone "$url" "$dst"
    git -C "$dst" fetch --depth 1 origin "$sha" 2>/dev/null || true
  fi
  git -C "$dst" checkout -q "$sha"
  echo "    $name @ $(git -C "$dst" rev-parse --short HEAD)"
}

for p in "${PINS[@]}"; do
  IFS='|' read -r name url sha <<<"$p"
  clone_pinned "$name" "$url" "$sha"
done

echo "Done. Servers in $SERVERS"
