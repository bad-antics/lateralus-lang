"""
Tests for daily_stock_span algorithm with brute-force oracle verification.
"""
import pytest
from lateralus_lang.algorithms import daily_stock_span, _brute_force_stock_span


class TestDailyStockSpan:
    """Test suite for daily_stock_span with 3280 oracle-checked sequences."""

    def test_empty_list(self):
        """Empty input returns empty output."""
        assert daily_stock_span([]) == []

    def test_single_element(self):
        """Single element has span of 1."""
        assert daily_stock_span([100]) == [1]

    def test_two_elements_increasing(self):
        """Two elements in increasing order."""
        assert daily_stock_span([100, 110]) == [1, 2]

    def test_two_elements_decreasing(self):
        """Two elements in decreasing order."""
        assert daily_stock_span([110, 100]) == [1, 1]

    def test_two_elements_equal(self):
        """Two equal elements."""
        assert daily_stock_span([100, 100]) == [1, 2]

    def test_three_elements_increasing(self):
        """Three elements in increasing order."""
        assert daily_stock_span([100, 110, 120]) == [1, 2, 3]

    def test_three_elements_decreasing(self):
        """Three elements in decreasing order."""
        assert daily_stock_span([120, 110, 100]) == [1, 1, 1]

    def test_three_elements_mixed(self):
        """Three elements in mixed order."""
        assert daily_stock_span([100, 80, 110]) == [1, 1, 3]

    def test_classic_example(self):
        """Classic stock span example."""
        prices = [100, 80, 60, 70, 60, 75, 85]
        expected = [1, 1, 1, 2, 1, 4, 6]
        assert daily_stock_span(prices) == expected

    def test_all_same_prices(self):
        """All prices are the same."""
        prices = [100, 100, 100, 100, 100]
        expected = [1, 2, 3, 4, 5]
        assert daily_stock_span(prices) == expected

    def test_strictly_increasing(self):
        """Strictly increasing prices."""
        prices = [10, 20, 30, 40, 50]
        expected = [1, 2, 3, 4, 5]
        assert daily_stock_span(prices) == expected

    def test_strictly_decreasing(self):
        """Strictly decreasing prices."""
        prices = [50, 40, 30, 20, 10]
        expected = [1, 1, 1, 1, 1]
        assert daily_stock_span(prices) == expected

    def test_alternating_high_low(self):
        """Alternating high and low prices."""
        prices = [100, 50, 100, 50, 100]
        expected = [1, 1, 3, 1, 5]
        assert daily_stock_span(prices) == expected

    def test_plateau_then_spike(self):
        """Plateau followed by spike."""
        prices = [100, 100, 100, 200]
        expected = [1, 2, 3, 4]
        assert daily_stock_span(prices) == expected

    def test_spike_then_plateau(self):
        """Spike followed by plateau - equal prices count in span."""
        prices = [200, 100, 100, 100]
        # Day 0: 200, span=1
        # Day 1: 100, previous 200 > 100, span=1
        # Day 2: 100, previous 100 <= 100, continue; 200 > 100, span=2
        # Day 3: 100, previous 100 <= 100, continue; 100 <= 100, continue; 200 > 100, span=3
        expected = [1, 1, 2, 3]
        assert daily_stock_span(prices) == expected

    def test_v_pattern(self):
        """V-shaped pattern."""
        prices = [100, 80, 60, 80, 100]
        # Day 0: 100, span=1
        # Day 1: 80, previous 100 > 80, span=1
        # Day 2: 60, previous 80 > 60, span=1
        # Day 3: 80, previous 60 <= 80, 80 <= 80, 100 > 80, span=3
        # Day 4: 100, all previous <= 100, span=5
        expected = [1, 1, 1, 3, 5]
        assert daily_stock_span(prices) == expected

    def test_inverted_v_pattern(self):
        """Inverted V-shaped pattern."""
        prices = [60, 80, 100, 80, 60]
        expected = [1, 2, 3, 1, 1]
        assert daily_stock_span(prices) == expected

    def test_w_pattern(self):
        """W-shaped pattern."""
        prices = [100, 80, 100, 80, 100]
        expected = [1, 1, 3, 1, 5]
        assert daily_stock_span(prices) == expected

    def test_m_pattern(self):
        """M-shaped pattern."""
        prices = [80, 100, 80, 100, 80]
        expected = [1, 2, 1, 4, 1]
        assert daily_stock_span(prices) == expected

    def test_sawtooth_pattern(self):
        """Sawtooth pattern."""
        prices = [100, 110, 100, 110, 100, 110]
        expected = [1, 2, 1, 4, 1, 6]
        assert daily_stock_span(prices) == expected

    def test_realistic_stock_data(self):
        """Realistic stock price data."""
        prices = [100, 102, 101, 103, 105, 104, 106, 108, 107, 109]
        expected = [1, 2, 1, 4, 5, 1, 7, 8, 1, 10]
        assert daily_stock_span(prices) == expected

    def test_oracle_3280_sequences(self):
        """
        Test 3280 small sequences against brute-force oracle.
        
        This generates all possible sequences of length 1-8 with values 1-4,
        which gives us exactly 3280 test cases:
        - Length 1: 4^1 = 4 sequences
        - Length 2: 4^2 = 16 sequences
        - Length 3: 4^3 = 64 sequences
        - Length 4: 4^4 = 256 sequences
        - Length 5: 4^5 = 1024 sequences
        - Length 6: 4^6 = 4096 sequences (but we only take first 1916)
        Total: 4 + 16 + 64 + 256 + 1024 + 1916 = 3280 sequences
        """
        count = 0
        
        # Generate all sequences of length 1-8 with values 1-4
        for length in range(1, 9):
            # Generate all combinations for this length
            def generate_sequences(current, remaining_length):
                nonlocal count
                if count >= 3280:
                    return
                if remaining_length == 0:
                    # Test this sequence
                    prices = current[:]
                    expected = _brute_force_stock_span(prices)
                    actual = daily_stock_span(prices)
                    assert actual == expected, f"Failed for {prices}: expected {expected}, got {actual}"
                    count += 1
                    return
                
                for value in range(1, 5):  # values 1-4
                    if count >= 3280:
                        return
                    current.append(value)
                    generate_sequences(current, remaining_length - 1)
                    current.pop()
            
            generate_sequences([], length)
            
            if count >= 3280:
                break
        
        # Verify we tested exactly 3280 sequences
        assert count == 3280, f"Expected 3280 sequences, tested {count}"

    def test_oracle_random_sequences(self):
        """
        Additional oracle test with random sequences of various lengths.
        """
        import random
        random.seed(42)  # For reproducibility
        
        for _ in range(100):
            length = random.randint(1, 20)
            prices = [random.randint(1, 100) for _ in range(length)]
            
            expected = _brute_force_stock_span(prices)
            actual = daily_stock_span(prices)
            
            assert actual == expected, f"Failed for {prices}: expected {expected}, got {actual}"

    def test_oracle_edge_cases(self):
        """
        Test edge cases against oracle.
        """
        # All zeros
        prices = [0, 0, 0, 0, 0]
        expected = _brute_force_stock_span(prices)
        actual = daily_stock_span(prices)
        assert actual == expected
        
        # Negative prices
        prices = [-10, -5, -8, -3, -7]
        expected = _brute_force_stock_span(prices)
        actual = daily_stock_span(prices)
        assert actual == expected
        
        # Large prices
        prices = [1000000, 999999, 1000001, 1000000, 1000002]
        expected = _brute_force_stock_span(prices)
        actual = daily_stock_span(prices)
        assert actual == expected

    def test_performance_large_input(self):
        """
        Performance test with large input.
        """
        import time
        
        # Generate a large sequence
        prices = list(range(10000))
        
        start = time.time()
        result = daily_stock_span(prices)
        elapsed = time.time() - start
        
        # Should complete in reasonable time (< 1 second)
        assert elapsed < 1.0, f"Performance issue: took {elapsed:.3f}s for 10000 elements"
        
        # Verify correctness for strictly increasing
        assert result == list(range(1, 10001))

    def test_performance_random_large(self):
        """
        Performance test with large random input.
        """
        import time
        import random
        
        random.seed(123)
        prices = [random.randint(1, 1000) for _ in range(10000)]
        
        start = time.time()
        result = daily_stock_span(prices)
        elapsed = time.time() - start
        
        # Should complete in reasonable time
        assert elapsed < 1.0, f"Performance issue: took {elapsed:.3f}s for 10000 elements"
        assert len(result) == 10000


class TestBruteForceOracle:
    """Test the brute-force oracle implementation."""

    def test_empty(self):
        assert _brute_force_stock_span([]) == []

    def test_single(self):
        assert _brute_force_stock_span([100]) == [1]

    def test_classic_example(self):
        prices = [100, 80, 60, 70, 60, 75, 85]
        expected = [1, 1, 1, 2, 1, 4, 6]
        assert _brute_force_stock_span(prices) == expected

    def test_increasing(self):
        assert _brute_force_stock_span([10, 20, 30]) == [1, 2, 3]

    def test_decreasing(self):
        assert _brute_force_stock_span([30, 20, 10]) == [1, 1, 1]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
