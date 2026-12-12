# When does a longer signal need a more expensive scan?

Take ten silent samples. With no triples, the scanner chooses its medium tier. Keep those same ten samples and pass two triples instead. Now it chooses high resolution. What changed?

The [tier selector](https://github.com/bad-antics/lateralus-lang/blob/def37c4b324690ffb9f90bc90d54127b3456e979/stdlib/grugbot/scanner.ltl) uses only the length of the list and the triple count supplied by the caller. The sample values never enter the calculation.

```ltl
let sig_len = len(signal)
let complexity_score = (sig_len * 0.15) + (triple_count * 1.5)
```

One triple carries the same weight as ten samples. For nonempty signals, think of the input as having an effective length of `len(signal) + 10 * triple_count`. The two strict less-than checks put the boundary values in the *higher* tier.

| Samples | Triples | Score | Tier |
| ---: | ---: | ---: | --- |
| 9 | 0 | 1.35 | 1 · cheap |
| 10 | 0 | 1.50 | 2 · medium |
| 29 | 0 | 4.35 | 2 · medium |
| 30 | 0 | 4.50 | 3 · high resolution |
| 10 | 2 | 4.50 | 3 · high resolution |
| 0 | 3 | skipped | 1 · cheap |

The last row catches a tempting mistake. An empty list returns immediately, even when the caller provides enough triples to reach 4.50. If you plot the tier as a function of length, handle zero separately.

## Run the six cases

With Python 3.10 or later, run the [example](scan_tiers.py) from the repository root.

```sh
python -m docs.scan_tiers
```

For a standalone check against the original revision `def37c4b324690ffb9f90bc90d54127b3456e979`, save the code below as `scan_tiers.py` in that checkout's root and run `python scan_tiers.py`.

At this revision the Python backend emits an invalid constant pattern elsewhere in the scanner (see [#1428](https://github.com/bad-antics/lateralus-lang/issues/1428)). The example extracts the three constants and the public selector unchanged from the local standard library. It compiles those declarations and six Lateralus calls together. Only run this with a trusted checkout.

```python
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import re
from lateralus_lang.compiler import Compiler, Target

source = Path("stdlib/grugbot/scanner.ltl").read_text(encoding="utf-8")
tiers = re.findall(r"^pub const TIER_.*", source, re.M)
selector = re.search(r"^pub fn screen_input_complexity\(.*?^}", source, re.M | re.S)
if len(tiers) != 3 or not selector:
    raise RuntimeError("The scanner source has changed. Check the example revision.")

cases = [(9, 0), (10, 0), (29, 0), (30, 0), (10, 2), (0, 3)]
calls = [f"    println(screen_input_complexity({[0] * n}, {t}))" for n, t in cases]
program = "\n".join([*tiers, selector[0], "fn main() {", *calls, "}"])
result = Compiler().compile_source(program, target=Target.PYTHON)
if not result.ok:
    raise RuntimeError(result.errors)

output = StringIO()
with redirect_stdout(output):
    exec(compile(result.python_src, "tiers.py", "exec"), {"__name__": "__main__"})
actual = output.getvalue().splitlines()
expected = ["1", "2", "2", "3", "3", "1"]
if actual != expected:
    raise AssertionError(f"Expected {expected}, got {actual}")
print(" ".join(actual))
```

Expected output

```text
1 2 2 3 3 1
```

Try changing the fifth pair to `(10, 1)`. The assertion should catch a 2 in place of the 3. The list still contains ten samples, but the effective length has dropped from 30 to 20.

This checks the choice of tier. It does not run the downstream matching routines or measure their speed.
