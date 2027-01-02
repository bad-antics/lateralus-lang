# When a perfect bigram score hides a different string

Imagine importing two product IDs, `abaca` and `acaba`. Your duplicate filter gives them a perfect match. Should you discard the second row?

## Run the experiment

Save this as `compare_ids.py` in the repository root and run `python compare_ids.py`. On this revision a standalone import tried to load a Python package named qgram. This runner puts the module and example in one temporary file, stripping the public visibility marker for local functions without editing the module.

```python
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path.cwd()
module = (root / "stdlib/qgram.ltl").read_text(encoding="utf-8")
example = """
let a = "abaca"
let b = "acaba"
print(jaccard(a, b, 2))
print(jaccard(a, b, 3))
if a == b { print("duplicate") } else { print("keep both") }
"""
with TemporaryDirectory() as folder:
    path = Path(folder) / "compare.ltl"
    path.write_text(module.replace("pub fn ", "fn ") + "\n" + example,
                    encoding="utf-8")
    output = subprocess.check_output(
        [sys.executable, "-m", "lateralus_lang", "run", str(path)],
        env=dict(os.environ, PYTHONPATH=str(root)), text=True)
    print(output, end="")
    if output.strip().splitlines() != ["1.0", "0.4", "keep both"]:
        raise SystemExit("Unexpected result")
```

Expected output

```text
1.0
0.4
keep both
```

## Trace the scores by hand

Use # to represent the module's boundary character, chr(1). Slide a two-character window across each padded ID.

| ID | Bigrams in order |
|---|---|
| abaca | #a ab ba ac ca a# |
| acaba | #a ac ca ab ba a# |

Jaccard divides the number of distinct shared windows by the number of distinct windows in either ID. Both sets have the same six members. Forming sets loses the order in which those windows appeared.

With three-character windows the module pads twice at each end. Each ID yields seven distinct windows. Four are shared (`##a`, `aba`, `aca`, `a##`). The union contains 7 + 7 − 4 = 10 windows, so the score falls to 4/10.

## Decide which rows to keep

Use the score to shortlist candidates. For literal product IDs, compare the original strings before dropping a row. A larger window distinguishes this pair, but exact equality is what makes deletion safe here.

Try changing the second ID to `abaca`. Update the expected lines to `1.0`, `1.0`, and `duplicate` to test the other branch.
