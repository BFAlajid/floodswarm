#!/bin/sh
# usage: jobs.sh <file with "storm box" lines>
while read i b; do [ -f street/${i}_$b.npz ] || { ./flood $b rain/${i}_$b.txt out/${i}_$b.bin 2>>flood.log && python3 extract.py $i $b >>extract.log 2>&1; }; done < $1
