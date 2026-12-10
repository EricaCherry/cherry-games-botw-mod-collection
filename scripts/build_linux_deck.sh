#!/usr/bin/env bash
# Cross-build SavageWindRecomp Linux x86_64 binary in WSL2 and upload to Steam Deck.
# Configure via environment variables before running:
#   export SW_SRC="/path/to/SavageWindRecomp"
#   export SW_BUILD="/root/sw-build"
#   export SW_DEPS="/root/sw-deps"
#   export DECK_HOST="deck@steamdeck.local"
#   export DECK_SSH_KEY="$HOME/.ssh/steamdeck_ed25519"
set -euo pipefail

SW_SRC="${SW_SRC:?Set SW_SRC to your patched SavageWindRecomp directory}"
SW_BUILD="${SW_BUILD:-/root/sw-build}"
SW_DEPS="${SW_DEPS:-/root/sw-deps}"
DECK_HOST="${DECK_HOST:-deck@steamdeck.local}"
DECK_SSH_KEY="${DECK_SSH_KEY:-$HOME/.ssh/steamdeck_ed25519}"

cp "$SW_SRC/runtime/dish_hold.h" \
   "$SW_SRC/runtime/dish_hold.c" \
   "$SW_SRC/runtime/poly_romance.h" \
   "$SW_SRC/runtime/poly_romance.c" \
   "$SW_SRC/runtime/shrine_skip.h" \
   "$SW_SRC/runtime/shrine_skip.c" \
   "$SW_SRC/runtime/food_limit.c" \
   "$SW_SRC/runtime/items.c" \
   "$SW_BUILD/runtime/"
cp "$SW_SRC/runtime/services/test_warp.c" "$SW_BUILD/runtime/services/"
cp "$SW_SRC/runtime/hle/framepace.c" "$SW_BUILD/runtime/hle/"

make -C "$SW_BUILD" B=build-linux DEPS="$SW_DEPS" -j"$(nproc)" build-linux/savagewind
ls -lh "$SW_BUILD/build-linux/savagewind"

scp -i "$DECK_SSH_KEY" "$SW_BUILD/build-linux/savagewind" \
  "$DECK_HOST:/home/deck/Applications/SavageWind/usr/bin/savagewind.new"
ssh -i "$DECK_SSH_KEY" "$DECK_HOST" \
  "chmod +x /home/deck/Applications/SavageWind/usr/bin/savagewind.new && mv -f /home/deck/Applications/SavageWind/usr/bin/savagewind.new /home/deck/Applications/SavageWind/usr/bin/savagewind"
echo "Deployed SavageWind binary to $DECK_HOST"
