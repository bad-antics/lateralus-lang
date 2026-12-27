"""Round-robin tournament fixture generator (circle-rotation algorithm)."""
from typing import Hashable, List, Optional, Tuple

Fixture = Tuple[Hashable, Hashable]
Round = List[Fixture]

def generate_rounds(participants: List[Hashable]) -> List[Round]:
    """Return rounds where every pair meets exactly once.

    Odd counts get a None BYE slot; fixtures against None are omitted,
    so exactly one participant rests per round.
    """
    players: List[Optional[Hashable]] = list(participants)
    if len(players) < 2:
        return []
    if len(players) % 2:
        players.append(None)
    n = len(players)
    rounds: List[Round] = []
    ring = players[:]
    for _ in range(n - 1):
        fixtures: Round = []
        for i in range(n // 2):
            home, away = ring[i], ring[n - 1 - i]
            if home is not None and away is not None:
                fixtures.append((home, away))
        rounds.append(fixtures)
        ring = [ring[0], ring[-1]] + ring[1:-1]
    return rounds

if __name__ == "__main__":
    names = ["A", "B", "C", "D"]
    result = generate_rounds(names)
    for index, fixtures in enumerate(result, 1):
        print(f"Round {index}: " + ", ".join(f"{a} vs {b}" for a, b in fixtures))
    print(f"Total rounds: {len(result)}")
    print(f"Total fixtures: {sum(len(r) for r in result)}")
