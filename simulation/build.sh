#!/bin/sh
# Builds everything from core/swarm.c. Needs gcc, clang with the wasm32 target, and wasm-ld.
set -e
cd "$(dirname "$0")"
mkdir -p build work
gcc -O3 -fno-math-errno -ffp-contract=off -Wall -Wextra -Wno-unused-function -o build/batch core/batch.c
gcc -O2 -fno-math-errno -ffp-contract=off -Wall -Wextra -Wno-unused-function -Wno-misleading-indentation -o build/test core/test.c
gcc -O2 -fno-math-errno -ffp-contract=off -shared -fPIC -o work/swarm.so core/swarm.c      # for scripts/second_opinion.py
clang --target=wasm32 -O3 -nostdlib -ffreestanding -fno-math-errno -ffp-contract=off -mbulk-memory -DMAXD=24 \
  -Wl,--no-entry -Wl,--strip-all -Wl,-z,stack-size=262144 \
  -Wl,--export=map_ptr -Wl,--export=map_load -Wl,--export=par -Wl,--export=defaults -Wl,--export=sim_init -Wl,--export=sim_step \
  -Wl,--export=set_loss -Wl,--export=set_range -Wl,--export=kill_drone -Wl,--export=total -Wl,--export=view -Wl,--export=score \
  -o build/swarm.wasm core/swarm.c
ls -l build
