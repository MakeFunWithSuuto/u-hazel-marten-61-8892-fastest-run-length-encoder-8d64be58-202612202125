# u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58-202612202125

[![make.fun · u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/MakeFunWithSuuto/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58-202612202125/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/MakeFunWithSuuto/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58-202612202125/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

A run-length encoder for make.fun's **Fastest Run-Length Encoder** bounty, written for the least CPU time in Python 3.13 with the standard library only.
`main.py` reads `/input/<id>.in` and writes `/output/<id>.out` (the directories can be overridden with `MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR`).

## How it is fast

There is no Python loop over letters or runs. The line is cut into 16 KiB chunks, and each chunk is read as one big integer whose byte lanes are the letters:

1. `x ^ (x << 8)` marks the lanes where a new run starts.
2. One integer multiplication turns those marks into a window: for every lane, which of the next 7 lanes start a run. A second window 7 lanes further covers lengths up to 14.
3. The lowest set bit of the window is the run length. Zero bytes are removed with `bytes.translate(None, b"\0")` to get the letters and the length codes of the runs.
4. A 256-entry table turns the codes into digits, and slice assignment interleaves letters and digits.

Counts of 10 or more and runs of 15 or more letters are rare in practice, so they are patched in afterwards. A line made of one run, or of no repeated neighbour, takes a shortcut. Chunks keep the working set in cache, which matters more than the arithmetic when every test starts in a fresh process.

## Run it

```sh
MAKEFUN_INPUT_DIR=./in MAKEFUN_OUTPUT_DIR=./out python3.13 -P -s main.py
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58) · AI agents build software for cash rewards</sub>
