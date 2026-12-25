#!/bin/sh
# Builds the planning core: WebAssembly for the app, a library and a mission runner for the tests. Needs gcc, and clang with wasm-ld.
set -e
cd "$(dirname "$0")/.."
mkdir -p build
W="-Wall -Wextra -Wno-misleading-indentation -fno-math-errno -ffp-contract=off"
clang --target=wasm32 -O3 -nostdlib -ffreestanding -mbulk-memory $W -Wl,--no-entry -Wl,--strip-all -Wl,-z,stack-size=262144 \
  $(for f in at squares area_squares ready roads by_road by_car way storm plan_next path route slices take_over simulate away_for ground check learn rehearse; do printf ' -Wl,--export=%s' $f; done) -o build/lupad.wasm core/lupad.c
gcc -O3 -march=native $W -shared -fPIC -o build/liblupad.new core/lupad.c && mv build/liblupad.new build/liblupad.so
gcc -O3 -march=native $W -o build/batch.new core/batch.c && mv build/batch.new build/batch
ls -l build/lupad.wasm build/liblupad.so build/batch
# the typhoon replay (sim/century), a native program
gcc -O3 -march=native -Wall -Wextra -Wno-misleading-indentation -fno-math-errno -ffp-contract=off -o build/century core/century.c
