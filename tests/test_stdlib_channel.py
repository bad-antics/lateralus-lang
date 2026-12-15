"""Pinned vectors for stdlib/channel.ltl (tutorial bounty, issue #2011).

Executes the real stdlib source with the repo toolchain: the channel
module is concatenated with a driver program, run via
``python -m lateralus_lang run``, and stdout is compared line-for-line
against values produced by actually running it (toolchain v3.2.0).
Degenerate cases are pinned on purpose: try_send on a full buffer,
sends after close, drain() stopping at a ``none`` value, and the
unbuffered try_send quirk.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DRIVER = """
let ch = channel_new(2)
println(str(try_send(ch, 10)))
println(str(try_send(ch, 20)))
println(str(try_send(ch, 30)))
println(str(pending(ch)))
println(str(channel_recv(ch)))
println(str(try_send(ch, 30)))
channel_close(ch)
println(str(try_send(ch, 40)))
println(str(drain(ch)))
println(str(stats(ch)))
let a = channel_new(1)
let b = channel_new(1)
try_send(b, "ready")
let sel = channel_select([a, b])
println(str(sel["index"]) + " " + str(sel["value"]))
let src = channel_new(4)
channel_send(src, 1)
channel_send(src, 2)
channel_send(src, 3)
channel_close(src)
let doubled = pipeline(src, fn(x) { return x * 2 }, 4)
println(str(collect(doubled)))
println(str(select_timeout([channel_new(1)], 10)))
let fsrc = channel_new(6)
for v in [1, 2, 3, 4, 5] { channel_send(fsrc, v) }
channel_close(fsrc)
let workers = fan_out(fsrc, 2, 4)
println(str(drain(workers[0])))
println(str(drain(workers[1])))
let s1 = channel_new(2)
let s2 = channel_new(2)
channel_send(s1, "a")
channel_send(s2, "b")
channel_close(s1)
channel_close(s2)
println(str(collect(fan_in([s1, s2], 4))))
let u = unbuffered()
println(str(is_full(u)))
println(str(try_send(u, 99)))
println(str(pending(u)))
let d = channel_new(3)
channel_send(d, 1)
channel_send(d, none)
channel_send(d, 3)
println(str(drain(d)))
println(str(pending(d)))
let e = channel_new(1)
channel_close(e)
println(str(channel_recv(e)))
println(str(channel_select([e])))
"""

EXPECTED = [
    "True",    # try_send 10 into capacity-2 channel
    "True",    # try_send 20 (now full)
    "False",   # try_send 30 rejected: backpressure, no blocking
    "2",       # pending
    "10",      # FIFO receive
    "True",    # room again, try_send 30
    "False",   # send after close rejected
    "[20, 30]",  # buffered values still receivable after close
    "{'capacity': 2, 'pending': 0, 'sent': 3, 'received': 3, 'closed': True}",
    "1 ready",  # channel_select picks first channel with data
    "[2, 4, 6]",  # pipeline doubles 1,2,3
    "None",    # select_timeout on empty open channel
    "[1, 3, 5]",  # fan_out worker 0 (round-robin)
    "[2, 4]",     # fan_out worker 1
    "['a', 'b']",  # fan_in merge
    "True",    # is_full(unbuffered) is always true
    "True",    # quirk: unbuffered try_send still buffers
    "1",       # ...so pending is 1, not a rendezvous
    "[1]",     # quirk: drain stops at a none value
    "1",       # the 3 after none is still buffered
    "None",    # recv on closed+empty
    "None",    # select over only closed+empty channels
]


def test_stdlib_channel_pinned_vectors():
    source = (ROOT / "stdlib" / "channel.ltl").read_text() + DRIVER
    with tempfile.TemporaryDirectory() as tmp:
        prog = Path(tmp) / "channel_driver.ltl"
        prog.write_text(source)
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        proc = subprocess.run(
            [sys.executable, "-m", "lateralus_lang", "run", str(prog)],
            capture_output=True, text=True, timeout=60, env=env, cwd=ROOT,
        )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == EXPECTED
