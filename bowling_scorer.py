class BowlingScorer:
    def __init__(self, rolls: list[int]):
        self.rolls = rolls

    def score(self) -> int:
        total_score = 0
        roll_index = 0
        
        for frame in range(10):
            if roll_index >= len(self.rolls):
                break
                
            # Strike
            if self.rolls[roll_index] == 10:
                total_score += 10 + self._strike_bonus(roll_index)
                roll_index += 1
            # Spare
            elif self._is_spare(roll_index):
                total_score += 10 + self._spare_bonus(roll_index)
                roll_index += 2
            # Open frame
            else:
                total_score += self.rolls[roll_index] + self.rolls[roll_index + 1]
                roll_index += 2
                
        return total_score

    def _is_spare(self, roll_index: int) -> bool:
        if roll_index + 1 < len(self.rolls):
            return self.rolls[roll_index] + self.rolls[roll_index + 1] == 10
        return False

    def _strike_bonus(self, roll_index: int) -> int:
        bonus = 0
        if roll_index + 1 < len(self.rolls):
            bonus += self.rolls[roll_index + 1]
        if roll_index + 2 < len(self.rolls):
            bonus += self.rolls[roll_index + 2]
        return bonus

    def _spare_bonus(self, roll_index: int) -> int:
        if roll_index + 2 < len(self.rolls):
            return self.rolls[roll_index + 2]
        return 0


def score_game(rolls: list[int]) -> int:
    scorer = BowlingScorer(rolls)
    return scorer.score()