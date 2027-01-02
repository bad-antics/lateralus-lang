"""
tests/test_sequent_peak.py - Test sequent-peak reservoir storage implementation
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

import pytest

from lateralus_lang.compiler import Compiler, Target


def compile_ok(src, target=Target.PYTHON, filename="<test>"):
    """Return True if source compiles without errors."""
    r = Compiler().compile_source(src, target=target, filename=filename)
    return r.ok


def python_src(src, filename="<test>"):
    """Compile LTL source and return the Python transpilation."""
    r = Compiler().compile_source(src, target=Target.PYTHON, filename=filename)
    assert r.ok, f"Compile failed: {r.errors}"
    return r.python_src


def run_ltl(src):
    """Compile and execute LTL source, return captured stdout."""
    import contextlib
    import io
    py = python_src(src)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(py, {"__builtins__": __builtins__})
    return buf.getvalue()


class TestSequentPeakStorage:
    """Test sequent-peak reservoir storage sizing algorithm."""
    
    def test_compilation(self):
        """Test that the sequent_peak.ltl file compiles successfully."""
        sequent_peak_path = pathlib.Path(__file__).parent.parent / "examples" / "rosetta" / "sequent_peak.ltl"
        with open(sequent_peak_path) as f:
            source = f.read()
        assert compile_ok(source, filename="sequent_peak.ltl")
    
    def test_basic_case(self):
        """Test basic case: inflows [1, 8, 2, 1], demand 3, expected storage 5."""
        source = """
fn sequent_peak_storage(inflows: list, demand: int) -> int {
    let n = len(inflows)
    if n == 0 { return 0 }
    
    let total_inflow = 0
    let i = 0
    while i < n {
        total_inflow = total_inflow + inflows[i]
        i = i + 1
    }
    let total_demand = demand * n
    if total_inflow < total_demand {
        return -1
    }
    
    let cum = []
    let total = 0
    i = 0
    while i < 2 * n {
        let idx = i % n
        total = total + (inflows[idx] - demand)
        cum = cum + [total]
        i = i + 1
    }
    
    let peak = cum[0]
    let peak_idx = 0
    i = 1
    while i < len(cum) {
        if cum[i] > peak {
            peak = cum[i]
            peak_idx = i
        }
        i = i + 1
    }
    
    let trough = cum[peak_idx]
    i = peak_idx + 1
    while i < len(cum) {
        if cum[i] < trough {
            trough = cum[i]
        }
        i = i + 1
    }
    
    return peak - trough
}

fn main() {
    let inflows = [1, 8, 2, 1]
    let demand = 3
    let storage = sequent_peak_storage(inflows, demand)
    print(storage)
}

main()
"""
        output = run_ltl(source)
        assert "5" in output
    
    def test_constant_inflow(self):
        """Test constant inflow equals demand."""
        source = """
fn sequent_peak_storage(inflows: list, demand: int) -> int {
    let n = len(inflows)
    if n == 0 { return 0 }
    
    let total_inflow = 0
    let i = 0
    while i < n {
        total_inflow = total_inflow + inflows[i]
        i = i + 1
    }
    let total_demand = demand * n
    if total_inflow < total_demand {
        return -1
    }
    
    let cum = []
    let total = 0
    i = 0
    while i < 2 * n {
        let idx = i % n
        total = total + (inflows[idx] - demand)
        cum = cum + [total]
        i = i + 1
    }
    
    let peak = cum[0]
    let peak_idx = 0
    i = 1
    while i < len(cum) {
        if cum[i] > peak {
            peak = cum[i]
            peak_idx = i
        }
        i = i + 1
    }
    
    let trough = cum[peak_idx]
    i = peak_idx + 1
    while i < len(cum) {
        if cum[i] < trough {
            trough = cum[i]
        }
        i = i + 1
    }
    
    return peak - trough
}

fn main() {
    let inflows = [5, 5, 5, 5]
    let demand = 5
    let storage = sequent_peak_storage(inflows, demand)
    print(storage)
}

main()
"""
        output = run_ltl(source)
        assert "0" in output
    
    def test_unsustainable_demand(self):
        """Test unsustainable demand returns -1."""
        source = """
fn sequent_peak_storage(inflows: list, demand: int) -> int {
    let n = len(inflows)
    if n == 0 { return 0 }
    
    let total_inflow = 0
    let i = 0
    while i < n {
        total_inflow = total_inflow + inflows[i]
        i = i + 1
    }
    let total_demand = demand * n
    if total_inflow < total_demand {
        return -1
    }
    
    let cum = []
    let total = 0
    i = 0
    while i < 2 * n {
        let idx = i % n
        total = total + (inflows[idx] - demand)
        cum = cum + [total]
        i = i + 1
    }
    
    let peak = cum[0]
    let peak_idx = 0
    i = 1
    while i < len(cum) {
        if cum[i] > peak {
            peak = cum[i]
            peak_idx = i
        }
        i = i + 1
    }
    
    let trough = cum[peak_idx]
    i = peak_idx + 1
    while i < len(cum) {
        if cum[i] < trough {
            trough = cum[i]
        }
        i = i + 1
    }
    
    return peak - trough
}

fn main() {
    let inflows = [1, 2, 3, 4]
    let demand = 10
    let storage = sequent_peak_storage(inflows, demand)
    print(storage)
}

main()
"""
        output = run_ltl(source)
        assert "-1" in output
    
    def test_single_element(self):
        """Test single element case."""
        source = """
fn sequent_peak_storage(inflows: list, demand: int) -> int {
    let n = len(inflows)
    if n == 0 { return 0 }
    
    let total_inflow = 0
    let i = 0
    while i < n {
        total_inflow = total_inflow + inflows[i]
        i = i + 1
    }
    let total_demand = demand * n
    if total_inflow < total_demand {
        return -1
    }
    
    let cum = []
    let total = 0
    i = 0
    while i < 2 * n {
        let idx = i % n
        total = total + (inflows[idx] - demand)
        cum = cum + [total]
        i = i + 1
    }
    
    let peak = cum[0]
    let peak_idx = 0
    i = 1
    while i < len(cum) {
        if cum[i] > peak {
            peak = cum[i]
            peak_idx = i
        }
        i = i + 1
    }
    
    let trough = cum[peak_idx]
    i = peak_idx + 1
    while i < len(cum) {
        if cum[i] < trough {
            trough = cum[i]
        }
        i = i + 1
    }
    
    return peak - trough
}

fn main() {
    let inflows = [10]
    let demand = 5
    let storage = sequent_peak_storage(inflows, demand)
    print(storage)
}

main()
"""
        output = run_ltl(source)
        assert "0" in output
    
    def test_varying_pattern(self):
        """Test varying pattern case."""
        source = """
fn sequent_peak_storage(inflows: list, demand: int) -> int {
    let n = len(inflows)
    if n == 0 { return 0 }
    
    let total_inflow = 0
    let i = 0
    while i < n {
        total_inflow = total_inflow + inflows[i]
        i = i + 1
    }
    let total_demand = demand * n
    if total_inflow < total_demand {
        return -1
    }
    
    let cum = []
    let total = 0
    i = 0
    while i < 2 * n {
        let idx = i % n
        total = total + (inflows[idx] - demand)
        cum = cum + [total]
        i = i + 1
    }
    
    let peak = cum[0]
    let peak_idx = 0
    i = 1
    while i < len(cum) {
        if cum[i] > peak {
            peak = cum[i]
            peak_idx = i
        }
        i = i + 1
    }
    
    let trough = cum[peak_idx]
    i = peak_idx + 1
    while i < len(cum) {
        if cum[i] < trough {
            trough = cum[i]
        }
        i = i + 1
    }
    
    return peak - trough
}

fn main() {
    let inflows = [2, 6, 4, 8]
    let demand = 5
    let storage = sequent_peak_storage(inflows, demand)
    print(storage)
}

main()
"""
        output = run_ltl(source)
        assert "3" in output
    
    def test_simple_case(self):
        """Test simple case."""
        source = """
fn sequent_peak_storage(inflows: list, demand: int) -> int {
    let n = len(inflows)
    if n == 0 { return 0 }
    
    let total_inflow = 0
    let i = 0
    while i < n {
        total_inflow = total_inflow + inflows[i]
        i = i + 1
    }
    let total_demand = demand * n
    if total_inflow < total_demand {
        return -1
    }
    
    let cum = []
    let total = 0
    i = 0
    while i < 2 * n {
        let idx = i % n
        total = total + (inflows[idx] - demand)
        cum = cum + [total]
        i = i + 1
    }
    
    let peak = cum[0]
    let peak_idx = 0
    i = 1
    while i < len(cum) {
        if cum[i] > peak {
            peak = cum[i]
            peak_idx = i
        }
        i = i + 1
    }
    
    let trough = cum[peak_idx]
    i = peak_idx + 1
    while i < len(cum) {
        if cum[i] < trough {
            trough = cum[i]
        }
        i = i + 1
    }
    
    return peak - trough
}

fn main() {
    let inflows = [1, 3]
    let demand = 2
    let storage = sequent_peak_storage(inflows, demand)
    print(storage)
}

main()
"""
        output = run_ltl(source)
        assert "1" in output
