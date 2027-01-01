import re
from typing import List, Tuple

class LoomFloatDetector:
    """
    Detects long floating-point numbers across repeating loom patterns
    in the Lateralus Python port compiler.
    """
    
    # Regex matching floating-point numbers, including long/high-precision ones
    LONG_FLOAT_PATTERN = re.compile(r'\b\d+\.\d+([eE][+-]?\d+)?\b')

    def __init__(self, threshold: int = 10):
        self.threshold = threshold

    def scan_pattern(self, pattern: str) -> List[Tuple[int, int, str]]:
        """
        Scans a repeating loom pattern string and returns a list of tuples containing
        (start_index, end_index, float_string) for floats whose fractional part 
        exceeds the length threshold.
        """
        results = []
        for match in self.LONG_FLOAT_PATTERN.finditer(pattern):
            float_str = match.group(0)
            parts = float_str.split('.')
            if len(parts) > 1:
                fractional_part = parts[1].split('e')[0].split('E')[0]
                if len(fractional_part) >= self.threshold:
                    results.append((match.start(), match.end(), float_str))
        return results

    def detect_across_repetition(self, base_pattern: str, repetitions: int) -> List[Tuple[int, str]]:
        """
        Expands a loom pattern by a given repetition factor and detects any long floats,
        returning their absolute positions in the expanded pattern along with the float value.
        """
        full_pattern = base_pattern * repetitions
        matches = self.scan_pattern(full_pattern)
        return [(start, val) for start, _, val in matches]