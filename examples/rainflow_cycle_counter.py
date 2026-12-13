"""
Rainflow Cycle Counting Implementation (Python Port + Lateralus Reference)
Issue #1944: Instant Bounty: [bounty] Rainflow cycle counting from a load history (Python port)
"""

class RainflowCycleCounter:
    @staticmethod
    def extract_reversals(load_history):
        """Extracts peak and valley turning points from load history."""
        if not load_history:
            return []
        
        reversals = [load_history[0]]
        for i in range(1, len(load_history) - 1):
            prev_val = load_history[i - 1]
            curr_val = load_history[i]
            next_val = load_history[i + 1]
            
            if (curr_val > prev_val and curr_val >= next_val) or \
               (curr_val < prev_val and curr_val <= next_val):
                if curr_val != reversals[-1]:
                    reversals.append(curr_val)
                    
        if len(load_history) > 1 and load_history[-1] != reversals[-1]:
            reversals.append(load_history[-1])
            
        return reversals

    @classmethod
    def count_cycles(cls, load_history):
        """
        ASTM E1049-85 Rainflow Cycle Counting Algorithm.
        Returns a list of tuples representing cycles: (range, mean).
        """
        reversals = cls.extract_reversals(load_history)
        cycles = []
        stack = []
        
        for point in reversals:
            stack.append(point)
            while len(stack) >= 3:
                X = abs(stack[-3] - stack[-2])
                Y = abs(stack[-2] - stack[-1])
                
                if X <= Y:
                    # Extract range Y (or X depending on implementation; ASTM standard: if X <= Y, form cycle X)
                    # Standard ASTM: compare X and Y where X is range of first three points, Y is range of subsequent.
                    # Actually, ASTM E1049: 
                    # 1. Read to next peak/valley (point). Let X be range between oldest 3 points.
                    # Let Y be range between middle and latest 3 points.
                    # If X <= Y, cycle corresponding to X is counted.
                    p1, p2, p3 = stack[-3], stack[-2], stack[-1]
                    range_val = abs(p2 - p1)