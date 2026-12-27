#!/usr/bin/env python3
"""Round-robin tournament fixture generator for Lateralus tooling and benchmarks.

Supports single and double round-robin tournament schedules for any list of participants,
handling odd participant counts automatically via a standard bye/rotation algorithm.
"""

from typing import Any, Dict, List, Tuple


class TournamentFixtureGenerator:
    """Generates round-robin tournament fixtures (schedules)."""

    def __init__(self, participants: List[str], double_round: bool = False) -> None:
        """Initialize the fixture generator.

        Args:
            participants: List of participant names or IDs.
            double_round: If True, generate home-and-away (double round-robin) fixtures.
                          If False, generate a single round-robin.
        """
        if not participants:
            raise ValueError("Participants list cannot be empty.")
        self.participants = list(participants)
        self.double_round = double_round

    def generate(self) -> List[Dict[str, Any]]:
        """Generate all rounds and matches for the tournament.

        Returns:
            A list of rounds, where each round is a dictionary containing:
            - 'round': integer round number (1-indexed)
            - 'matches': list of tuples/dicts representing pairings (home, away)
        """
        participants = list(self.participants)
        
        # If odd number of participants, add a 'BYE' placeholder
        has_bye = len(participants) % 2 != 0
        if has_bye:
            participants.append("BYE")

        n = len(participants)
        num_rounds = n - 1
        half_n = n // 2

        single_round_fixtures: List[List[Tuple[str, str]]] = []

        # Circle method algorithm for round-robin rotation
        rotation = list(participants)
        for r in range(num_rounds):
            round_matches: List[Tuple[str, str]] = []
            for i in range(half_n):
                home = rotation[i]
                away = rotation[n - 1 - i]
                
                # Alternate home/away slightly or keep fixed depending on algorithm;
                # standard circle method fixes the first element at index 0.
                if r % 2 == 1 and i == 0:
                    round_matches.append((away, home))
                else:
                    round_matches.append((home, away))
            
            single_round_fixtures.append(round_matches)
            
            # Rotate list: keep rotation[0] fixed, shift the rest
            rotation = [rotation[0]] + [rotation[-1]] + rotation[1:-1]

        # Filter out 'BYE' matches and structure the output
        all_rounds: List[Dict[str, Any]] = []
        round_counter = 1

        # First half (Single Round-Robin or first leg of Double Round-Robin)
        for round_matches in single_round_fixtures:
            filtered_matches = [
                {"home": m[0], "away": m[1]}
                for m in round_matches
                if m[0] != "BYE" and m[1] != "BYE"
            ]
            if filtered_matches:
                all_rounds.append({
                    "round": round_counter,
                    "matches": filtered_matches
                })
                round_counter += 1

        # Second half for double round-robin (swap home and away)
        if self.double_round:
            for round_matches in single_round_fixtures:
                filtered_matches = [
                    {"home": m[1], "away": m[0]}  # Swapped
                    for m in round_matches
                    if m[0] != "BYE" and m[1] != "BYE"
                ]
                if filtered_matches:
                    all_rounds.append({
                        "round": round_counter,
                        "matches": filtered_matches
                    })
                    round_counter += 1

        return all_rounds


if __name__ == "__main__":
    import sys
    teams = sys.argv[1:] if len(sys.argv) > 1 else ["Alpha", "Beta", "Gamma", "Delta"]
    gen = TournamentFixtureGenerator(teams, double_round=True)
    for r in gen.generate():
        print(f"Round {r['round']}:")
        for match in r["matches"]:
            print(f"  {match['home']} vs {match['away']}")