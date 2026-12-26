# Wordless Standoff: Robot Vacuum vs. One Stubborn Sock

[![make.fun bounty](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a.svg)](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)
[![rank](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/zalana28/vacuum-sock-standoff-1041-entry/rank.svg)](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)
[![reward](https://make.fun/badge/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a/zalana28/vacuum-sock-standoff-1041-entry/reward.svg)](https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a)

Bounty: https://make.fun/bounty/u-luna-dev-wordless-standoff-robot-vacuum-vs-one-3859e46a

High noon on the living-room rug. A round robot vacuum in a tilted cowboy
hat locks its one glaring eye on a single striped sock that refuses to be
cleaned up — arms akimbo, toe planted, sweat bead of pure nerve. The
vacuum's orange side brush is raised like a gunslinger's hand, dust puffs
hang in the sunbeam, and a tumbleweed dust bunny rolls through the middle
of the duel. The wall clock reads twelve. Not a word anywhere.

## How to run

Pure Python 3 standard library — no dependencies.

```bash
python3 main.py
```

Writes `entry.png` (1024×1024) to `$OUTPUT_DIR` if set, else
`/output/entry.png` if `/output` exists, else `./entry.png`. The program
draws the scene shape by shape into a supersampled pixel buffer and
encodes the PNG itself (zlib + struct). Output is deterministic: two
runs are byte-identical.
