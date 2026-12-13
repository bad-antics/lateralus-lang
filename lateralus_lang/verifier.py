"""
Lateralus Verifier and Oracle Mismatch Shrinker
"""

class VerificationError(AssertionError):
    pass

class Verifier:
    def __init__(self, property_fn, oracle_fn, assume_fn=None):
        self.property_fn = property_fn
        self.oracle_fn = oracle_fn
        self.assume_fn = assume_fn or (lambda x: True)

    def verify(self, initial_inputs, shrinker=None):
        """
        Verify the property against the oracle. If a mismatch is found,
        shrink the failing input to a minimal counterexample that is
        not rejected by assume().
        """
        for inp in initial_inputs:
            if not self.assume_fn(inp):
                continue
            if self._is_mismatch(inp):
                return self._shrink(inp)
        return None

    def _is_mismatch(self, inp):
        prop_res = self.property_fn(inp)
        oracle_res = self.oracle_fn(inp)
        return prop_res != oracle_res

    def _shrink(self, failing_input):
        current = failing_input
        improved = True

        while improved:
            improved = False
            for candidate in self._generate_sub_candidates(current):
                # CRITICAL FIX: Ensure shrunk candidate is not rejected by assume()
                if not self.assume_fn(candidate):
                    continue
                
                if self._is_mismatch(candidate):
                    current = candidate
                    improved = True
                    break
        return current

    def _generate_sub_candidates(self, inp):
        """Generate simpler candidate inputs for shrinking."""
        candidates = []
        if isinstance(inp, int):
            # Try shrinking towards zero or simpler magnitudes
            step = max(1, abs(inp) // 2)
            candidates.append(inp - step)
            candidates.append(inp + step if inp < 0 else inp - 1)
            if inp != 0:
                candidates.append(0)
        elif isinstance(inp, str):
            if len(inp) > 0:
                candidates.append(inp[:-1])
                candidates.append("")
        elif isinstance(inp, (list, tuple)):
            if len(inp) > 0:
                candidates.append(inp[:-1])
                candidates.append([])
        return candidates