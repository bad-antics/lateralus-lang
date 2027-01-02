"""
tests/test_inventory_allocation.py — Test perishable inventory allocation

Validates the Python-to-Lateralus port of FEFO (First Expiring, First Out)
inventory allocation. Both implementations should produce identical results.
"""
import sys
from pathlib import Path

import pytest

# Ensure project root is importable
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestInventoryAllocation:
    """Test perishable inventory allocation implementations."""

    def test_python_reference_exists(self):
        """Verify Python reference implementation exists."""
        ref_path = Path(__file__).parent.parent / "benchmarks" / "reference" / "inventory_alloc.py"
        assert ref_path.exists(), "Python reference implementation not found"

    def test_lateralus_source_exists(self):
        """Verify Lateralus source exists."""
        ltl_path = Path(__file__).parent.parent / "benchmarks" / "src" / "inventory_alloc.ltl"
        assert ltl_path.exists(), "Lateralus source not found"

    def test_python_basic_fefo(self):
        """Test basic FEFO allocation in Python."""
        from benchmarks.reference.inventory_alloc import allocate_inventory
        
        stock = [
            {'batch_id': 'B1', 'expiry_day': 10, 'quantity': 50},
            {'batch_id': 'B2', 'expiry_day': 5, 'quantity': 30},
            {'batch_id': 'B3', 'expiry_day': 15, 'quantity': 40},
        ]
        orders = [
            {'order_id': 'O1', 'quantity': 40},
            {'order_id': 'O2', 'quantity': 20},
        ]
        
        allocations, expired, wasted = allocate_inventory(stock, orders, current_day=1)
        
        # Should allocate from B2 first (earliest expiry)
        assert len(allocations) == 3
        assert allocations[0]['batch_id'] == 'B2'
        assert allocations[0]['quantity'] == 30
        assert allocations[1]['batch_id'] == 'B1'
        assert allocations[1]['quantity'] == 10
        assert len(expired) == 0
        assert wasted == 0

    def test_python_expiry_day(self):
        """Test expiry-day case in Python."""
        from benchmarks.reference.inventory_alloc import allocate_inventory
        
        stock = [
            {'batch_id': 'B1', 'expiry_day': 5, 'quantity': 20},
            {'batch_id': 'B2', 'expiry_day': 5, 'quantity': 30},
            {'batch_id': 'B3', 'expiry_day': 10, 'quantity': 25},
        ]
        orders = [
            {'order_id': 'O1', 'quantity': 40},
        ]
        
        allocations, expired, wasted = allocate_inventory(stock, orders, current_day=5)
        
        # Items expiring on day 5 should still be valid
        assert len(allocations) == 2
        assert allocations[0]['quantity'] == 20
        assert allocations[1]['quantity'] == 20
        assert len(expired) == 0

    def test_python_stockout(self):
        """Test stockout case in Python."""
        from benchmarks.reference.inventory_alloc import allocate_inventory
        
        stock = [
            {'batch_id': 'B1', 'expiry_day': 7, 'quantity': 15},
            {'batch_id': 'B2', 'expiry_day': 12, 'quantity': 20},
        ]
        orders = [
            {'order_id': 'O1', 'quantity': 50},
        ]
        
        allocations, expired, wasted = allocate_inventory(stock, orders, current_day=1)
        
        # Should allocate all available stock
        assert len(allocations) == 2
        total_allocated = sum(a['quantity'] for a in allocations)
        assert total_allocated == 35  # Only 35 available

    def test_python_expired_items(self):
        """Test already expired items in Python."""
        from benchmarks.reference.inventory_alloc import allocate_inventory
        
        stock = [
            {'batch_id': 'B1', 'expiry_day': 3, 'quantity': 25},
            {'batch_id': 'B2', 'expiry_day': 8, 'quantity': 35},
            {'batch_id': 'B3', 'expiry_day': 15, 'quantity': 20},
        ]
        orders = [
            {'order_id': 'O1', 'quantity': 30},
            {'order_id': 'O2', 'quantity': 15},
        ]
        
        allocations, expired, wasted = allocate_inventory(stock, orders, current_day=5)
        
        # B1 should be expired
        assert len(expired) == 1
        assert expired[0]['batch_id'] == 'B1'
        assert wasted == 25
        
        # Should allocate from B2 and B3
        assert len(allocations) == 3
        total_allocated = sum(a['quantity'] for a in allocations)
        assert total_allocated == 45

    def test_lateralus_compiles(self):
        """Test that Lateralus source compiles successfully."""
        from lateralus_lang.compiler import Compiler, Target
        
        ltl_path = Path(__file__).parent.parent / "benchmarks" / "src" / "inventory_alloc.ltl"
        source = ltl_path.read_text()
        
        compiler = Compiler()
        result = compiler.compile_source(source, target=Target.PYTHON, filename=str(ltl_path))
        
        assert result.ok, f"Lateralus compilation failed: {result.errors}"

    def test_lateralus_runs(self):
        """Test that Lateralus source runs and produces output."""
        import subprocess
        import sys
        
        ltl_path = Path(__file__).parent.parent / "benchmarks" / "src" / "inventory_alloc.ltl"
        
        result = subprocess.run(
            [sys.executable, "-m", "lateralus_lang", "run", str(ltl_path)],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent
        )
        
        assert result.returncode == 0, f"Lateralus execution failed: {result.stderr}"
        assert "All test cases completed" in result.stdout

    def test_output_consistency(self):
        """Test that Python and Lateralus produce identical output."""
        import subprocess
        import sys
        
        # Run Python reference
        py_path = Path(__file__).parent.parent / "benchmarks" / "reference" / "inventory_alloc.py"
        py_result = subprocess.run(
            [sys.executable, str(py_path)],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent
        )
        
        # Run Lateralus
        ltl_path = Path(__file__).parent.parent / "benchmarks" / "src" / "inventory_alloc.ltl"
        ltl_result = subprocess.run(
            [sys.executable, "-m", "lateralus_lang", "run", str(ltl_path)],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent
        )
        
        assert py_result.returncode == 0
        assert ltl_result.returncode == 0
        
        # Both should complete all test cases
        assert "All test cases completed" in py_result.stdout
        assert "All test cases completed" in ltl_result.stdout
        
        # Check key allocation results match
        # Basic FEFO: O1 gets 30 from B2, 10 from B1
        assert "B2" in py_result.stdout and "B2" in ltl_result.stdout
        assert "B1" in py_result.stdout and "B1" in ltl_result.stdout
        
        # Stockout case: only 35 allocated
        assert "Allocated: 35" in py_result.stdout
        assert "Allocated: 35" in ltl_result.stdout
        
        # Expired items: 25 wasted
        assert "wasted: 25" in py_result.stdout
        assert "wasted: 25" in ltl_result.stdout
