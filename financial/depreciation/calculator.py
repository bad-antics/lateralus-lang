"""
Fixed-Asset Depreciation Calculator in Python.
Supports multiple standard depreciation methods:
- Straight-Line (SL)
- Declaring Balance (DB)
- Double-Declaring Balance (DDB)
- Sum-of-the-Years'-Digits (SYD)
"""

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class DepreciationScheduleEntry:
    period: int
    beginning_book_value: float
    depreciation_expense: float
    accumulated_depreciation: float
    ending_book_value: float


class DepreciationCalculator:
    """Calculates fixed-asset depreciation schedules using standard accounting methods."""

    @staticmethod
    def validate_inputs(cost: float, salvage_value: float, useful_life: int) -> None:
        if cost < 0:
            raise ValueError("Asset cost cannot be negative.")
        if salvage_value < 0:
            raise ValueError("Salvage value cannot be negative.")
        if salvage_value > cost:
            raise ValueError("Salvage value cannot exceed asset cost.")
        if useful_life <= 0:
            raise ValueError("Useful life must be a positive integer.")

    @classmethod
    def straight_line(cls, cost: float, salvage_value: float, useful_life: int) -> List[DepreciationScheduleEntry]:
        """Calculates Straight-Line depreciation schedule."""
        cls.validate_inputs(cost, salvage_value, useful_life)
        depreciable_amount = cost - salvage_value
        annual_depreciation = depreciable_amount / useful_life

        schedule = []
        accumulated_depreciation = 0.0
        book_value = cost

        for period in range(1, useful_life + 1):
            beginning_book_value = book_value
            expense = annual_depreciation
            
            # Ensure we do not depreciate past the salvage value on the final period
            if period == useful_life or (beginning_book_value - expense) < salvage_value:
                expense = max(0.0, beginning_book_value - salvage_value)

            accumulated_depreciation += expense
            ending_book_value = beginning_book_value - expense
            book_value = ending_book_value

            schedule.append(
                DepreciationScheduleEntry(
                    period=period,
                    beginning_book_value=round(beginning_book_value, 2),
                    depreciation_expense=round(expense, 2),
                    accumulated_depreciation=round(accumulated_depreciation, 2),
                    ending_book_value=round(ending_book_value, 2),
                )
            )

        return schedule

    @classmethod
    def declining_balance(
        cls, cost: float, salvage_value: float, useful_life: int, rate_multiplier: float = 2.0
    ) -> List[DepreciationScheduleEntry]:
        """Calculates Declaring Balance / Double-Declaring Balance depreciation schedule."""
        cls.validate_inputs(cost, salvage_value, useful_life)
        
        straight_line_rate = 1.0 / useful_life
        db_rate = straight_line_rate * rate_multiplier

        schedule = []
        accumulated_depreciation = 0.0
        book_value = cost

        for period in range(1, useful_life + 1):
            beginning_book_value = book_value
            if beginning_book_value <= salvage_value:
                expense = 0.0
            else:
                expense = beginning_book_value * db_rate
                # Do not depreciate below salvage value
                if beginning_book_value - expense < salvage_value:
                    expense = beginning_book_value - salvage_value

            accumulated_depreciation += expense
            ending_book_value = beginning_book_value - expense
            book_value = ending_book_value

            schedule.append(
                DepreciationScheduleEntry(
                    period=period,
                    beginning_book_value=round(beginning_book_value, 2),
                    depreciation_expense=round(expense, 2),
                    accumulated_depreciation=round(accumulated_depreciation, 2),
                    ending_book_value=round(ending_book_value, 2),
                )
            )

        return schedule

    @classmethod
    def double_declining_balance(cls, cost: float, salvage_value: float, useful_life: int) -> List[DepreciationScheduleEntry]:
        """Calculates Double-Declaring Balance (DDB) depreciation schedule."""
        return cls.declining_balance(cost, salvage_value, useful_life, rate_multiplier=2.0)

    @classmethod
    def sum_of_years_digits(cls, cost: float, salvage_value: float, useful_life: int) -> List[DepreciationScheduleEntry]:
        """Calculates Sum-of-the-Years'-Digits (SYD) depreciation schedule."""
        cls.validate_inputs(cost, salvage_value, useful_life)
        depreciable_amount = cost - salvage_value
        syd_denominator = (useful_life * (useful_life + 1)) // 2

        schedule = []
        accumulated_depreciation = 0.0
        book_value = cost

        for period in range(1, useful_life + 1):
            beginning_book_value = book_value
            remaining_life = useful_life - period + 1
            expense = depreciable_amount * (remaining_life / syd_denominator)

            if period == useful_life or (beginning_book_value - expense) < salvage_value:
                expense = max(0.0, beginning_book_value - salvage_value)

            accumulated_depreciation += expense
            ending_book_value = beginning_book_value - expense
            book_value = ending_book_value

            schedule.append(
                DepreciationScheduleEntry(
                    period=period,
                    beginning_book_value=round(beginning_book_value, 2),
                    depreciation_expense=round(expense, 2),
                    accumulated_depreciation=round(accumulated_depreciation, 2),
                    ending_book_value=round(ending_book_value, 2),
                )
            )

        return schedule