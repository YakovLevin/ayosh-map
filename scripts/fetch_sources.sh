#!/usr/bin/env bash
# Downloads the source data, pinned to the versions this map was built from.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p sources; cd sources
get(){ [ -d "$2" ] && return; git init -q "$2"; git -C "$2" fetch -q --depth 1 "https://github.com/$1" "$3"; git -C "$2" checkout -q FETCH_HEAD; }
get btselem/main-map-geojson main-map-geojson c80ebba9e2de19666b80b23b43041330da649fb9
get nickrolle-rgb/Palestine-Land-Loss Palestine-Land-Loss 8ac63100cdf577e014922bf3dc5d5a8a08adfe9c
get rob-cr/israel_settlements israel_settlements c593a934c424a897fc8a83e236b0b0303c4a6f24
[ -d package ] || { npm pack leaflet@1.9.4 >/dev/null; tar xzf leaflet-1.9.4.tgz; rm leaflet-1.9.4.tgz; }
