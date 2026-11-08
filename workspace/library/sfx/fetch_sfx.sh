#!/usr/bin/env bash
# Downloads the Mixkit SFX this kit uses. Mixkit's Sound Effects Free License allows use in videos
# but not redistribution of the raw files, so they're fetched here instead of committed.
set -uo pipefail
cd "$(dirname "$0")"
while read -r id name; do
  [ -s "$name" ] && continue
  curl -fsSL -o "$name" "https://assets.mixkit.co/active_storage/sfx/$id/$id.${name##*.}" \
    || { rm -f "$name"; echo "failed: $name (mixkit id $id)"; }
done <<'LIST'
1485 attention_hit_metal-woosh.wav
2789 attention_sword_samurai-impact.wav
1476 attention_sword_slash-swoosh.mp3
2902 emphasis_boom_deep-intro.wav
498 emphasis_impact_deep-heartbeat.wav
788 important_impact_big-cinematic.mp3
2908 important_impact_trailer-epic.wav
1143 important_impact_whoosh-deep.mp3
645 suspense_riser_cinematic-synth.wav
790 suspense_riser_cinematic-trailer.wav
2283 suspense_riser_mysterious-brass.wav
1474 transition_swoosh_windy.wav
1492 transition_whoosh_cinematic-fast.wav
1490 transition_whoosh_fast.wav
1489 transition_woosh_air.wav
LIST
