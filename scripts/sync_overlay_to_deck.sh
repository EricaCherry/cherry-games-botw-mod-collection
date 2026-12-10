#!/usr/bin/env bash
# Sync merged SWMM+ overlay to Steam Deck with checksum verification for key packed files.
# Configure via environment variables:
#   export SWMM_OVERLAY="/mnt/c/Users/<you>/AppData/Local/SWMM/overlay"
#   export DECK_HOST="deck@steamdeck.local"
#   export DECK_SSH_KEY="$HOME/.ssh/steamdeck_ed25519"
set -euo pipefail

SWMM_OVERLAY="${SWMM_OVERLAY:?Set SWMM_OVERLAY to your local SWMM overlay directory}"
DECK_HOST="${DECK_HOST:-deck@steamdeck.local}"
DECK_SSH_KEY="${DECK_SSH_KEY:-$HOME/.ssh/steamdeck_ed25519}"
DECK_MODS="${DECK_MODS:-~/.local/share/savagewind/mods/SWMM_Overlay}"
SSH_OPTS="-i $DECK_SSH_KEY -o BatchMode=yes -c aes128-gcm@openssh.com"

rsync -rlt --delete --no-perms --no-owner --no-group --size-only --stats \
  -e "ssh $SSH_OPTS" \
  "$SWMM_OVERLAY/" \
  "$DECK_HOST:$DECK_MODS/"

# Checksum-sync packed archives whose compressed sizes can match closely after edits
for rel in \
  Actor/ActorInfo.product.sbyml \
  System/Resource/ResourceSizeTable.product.srsizetable \
  Pack/Bootup.pack \
  Pack/Bootup_USen.pack \
  Event/ \
  aoc/0010/Map/MainField/I-7/I-7_Static.smubin \
  aoc/0010/Map/MainField/I-7/I-7_Dynamic.smubin; do
  if [ -e "$SWMM_OVERLAY/$rel" ]; then
    rsync -rlt --no-perms --no-owner --no-group --checksum \
      -e "ssh $SSH_OPTS" \
      "$SWMM_OVERLAY/$rel" \
      "$DECK_HOST:$DECK_MODS/$rel"
  fi
done
echo "Overlay sync complete -> $DECK_HOST:$DECK_MODS"
