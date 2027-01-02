from itertools import combinations
from round_robin import generate_rounds

def check(count):
    players = list(range(count))
    rounds = generate_rounds(players)
    fixtures = [f for r in rounds for f in r]
    assert len(fixtures) == count * (count - 1) // 2
    assert {tuple(sorted(f)) for f in fixtures} == set(combinations(players, 2))
    for r in rounds:
        seen = [p for f in r for p in f]
        assert len(seen) == len(set(seen))
    if count % 2:
        assert len(rounds) == count
        for player in players:
            byes = sum(player not in [p for f in r for p in f] for r in rounds)
            assert byes == 1
    assert generate_rounds(players) == rounds  # deterministic

for n in (2, 4, 5, 6, 7):
    check(n)
assert generate_rounds([]) == []
assert generate_rounds(["A"]) == []
print("all round-robin checks passed")
