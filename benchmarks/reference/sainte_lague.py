"""Sainte-Laguë seat allocation method - Python reference implementation.

The Sainte-Laguë method distributes seats among parties proportionally.
Each seat goes to the party with the largest quotient: votes / (2 * seats_won + 1).
Ties are broken by input order (first party wins).
"""


def sainte_lague(votes: list[int], seats: int) -> list[int]:
    """Allocate seats using the Sainte-Laguë method.
    
    Args:
        votes: List of vote counts for each party
        seats: Total number of seats to allocate
        
    Returns:
        List of seat counts for each party (same order as input)
    """
    n_parties = len(votes)
    allocated = [0] * n_parties
    
    for _ in range(seats):
        # Find party with largest quotient using cross multiplication
        # to avoid floating point: votes[i] / (2*allocated[i]+1) > votes[j] / (2*allocated[j]+1)
        # becomes: votes[i] * (2*allocated[j]+1) > votes[j] * (2*allocated[i]+1)
        best_party = 0
        for i in range(1, n_parties):
            # Compare: votes[i] / (2*allocated[i]+1) vs votes[best_party] / (2*allocated[best_party]+1)
            # Cross multiply: votes[i] * (2*allocated[best_party]+1) vs votes[best_party] * (2*allocated[i]+1)
            lhs = votes[i] * (2 * allocated[best_party] + 1)
            rhs = votes[best_party] * (2 * allocated[i] + 1)
            if lhs > rhs:
                best_party = i
        allocated[best_party] += 1
    
    return allocated


if __name__ == "__main__":
    # Example from the issue: 60, 25, 15 votes with 7 seats should give 4, 2, 1
    votes = [60, 25, 15]
    seats = 7
    result = sainte_lague(votes, seats)
    print(f"Votes: {votes}")
    print(f"Seats: {seats}")
    print(f"Allocation: {result}")
    
    # Additional test cases
    print("\nTest: Equal votes")
    print(sainte_lague([100, 100, 100], 6))  # Should be [2, 2, 2]
    
    print("\nTest: Zero votes")
    print(sainte_lague([0, 100, 0], 3))  # Should be [0, 3, 0]
    
    print("\nTest: Single party")
    print(sainte_lague([1000], 5))  # Should be [5]
