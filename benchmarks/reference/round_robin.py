"""Round-robin tournament fixture generator using circle-rotation algorithm.

Generates fixtures so that every participant plays every other participant
exactly once. Handles odd participant counts by adding a BYE participant.
"""


def generate_round_robin(participants):
    """Generate round-robin fixtures using circle-rotation algorithm.
    
    Args:
        participants: List of participant IDs
        
    Returns:
        List of rounds, where each round is a list of (player1, player2) tuples.
        BYE is represented as None.
    """
    # Add BYE if odd number of participants
    players = list(participants)
    if len(players) % 2 == 1:
        players.append(None)  # BYE
    
    n = len(players)
    rounds = []
    
    # Circle rotation algorithm
    # Fix first player, rotate the rest
    fixed = players[0]
    rotating = players[1:]
    
    for _ in range(n - 1):
        round_fixtures = []
        
        # First match: fixed player vs first in rotating list
        round_fixtures.append((fixed, rotating[0]))
        
        # Remaining matches: pair from outside in
        for i in range(1, n // 2):
            player1 = rotating[i]
            player2 = rotating[n - 1 - i]
            round_fixtures.append((player1, player2))
        
        rounds.append(round_fixtures)
        
        # Rotate: move last element to front
        rotating = [rotating[-1]] + rotating[:-1]
    
    return rounds


def count_fixtures(rounds):
    """Count total number of fixtures (excluding BYE matches)."""
    return sum(1 for r in rounds for p1, p2 in r if p1 is not None and p2 is not None)


def validate_round_robin(participants, rounds):
    """Validate that the generated fixtures are correct.
    
    Checks:
    - Every unordered participant pair appears exactly once
    - No participant appears twice in the same round
    - Every participant gets exactly one BYE when count is odd
    """
    participants = list(participants)
    n = len(participants)
    
    # Check all pairs appear exactly once
    pairs_seen = set()
    for round_fixtures in rounds:
        for p1, p2 in round_fixtures:
            if p1 is None or p2 is None:
                continue
            pair = tuple(sorted([p1, p2]))
            assert pair not in pairs_seen, f"Duplicate pair: {pair}"
            pairs_seen.add(pair)
    
    expected_pairs = n * (n - 1) // 2
    assert len(pairs_seen) == expected_pairs, \
        f"Expected {expected_pairs} pairs, got {len(pairs_seen)}"
    
    # Check no participant appears twice in same round
    for round_fixtures in rounds:
        seen_in_round = set()
        for p1, p2 in round_fixtures:
            if p1 is not None:
                assert p1 not in seen_in_round, f"{p1} appears twice in round"
                seen_in_round.add(p1)
            if p2 is not None:
                assert p2 not in seen_in_round, f"{p2} appears twice in round"
                seen_in_round.add(p2)
    
    # Check BYE distribution for odd participant counts
    if n % 2 == 1:
        bye_count = {p: 0 for p in participants}
        for round_fixtures in rounds:
            for p1, p2 in round_fixtures:
                if p1 is None and p2 is not None:
                    bye_count[p2] += 1
                elif p2 is None and p1 is not None:
                    bye_count[p1] += 1
        
        for p, count in bye_count.items():
            assert count == 1, f"{p} has {count} BYEs, expected 1"
    
    return True


if __name__ == "__main__":
    # Test with 4 participants
    participants = ["A", "B", "C", "D"]
    rounds = generate_round_robin(participants)
    
    print(f"Participants: {participants}")
    print(f"Total rounds: {len(rounds)}")
    print(f"Total fixtures: {count_fixtures(rounds)}")
    print()
    
    for i, round_fixtures in enumerate(rounds, 1):
        matches = [f"{p1} vs {p2}" if p2 is not None else f"{p1} BYE" 
                   for p1, p2 in round_fixtures]
        print(f"Round {i}: {', '.join(matches)}")
    
    print()
    validate_round_robin(participants, rounds)
    print("✓ Validation passed")
