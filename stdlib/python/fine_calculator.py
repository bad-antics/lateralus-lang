"""
Library due-date fine calculator library module.
Provides robust calculation of fines for overdue library materials with
configurable policy tiers, flat/daily rates, member exemptions, and caps.
"""

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Union, Dict, Any, Optional

DateType = Union[date, datetime, str]


class FineCalculator:
    """Calculates overdue fines for library materials based on customizable policies."""

    DEFAULT_POLICY = {
        "daily_rate": Decimal("0.50"),
        "grace_period_days": 0,
        "max_fine": Decimal("50.00"),
        "flat_fee": Decimal("0.00"),
    }

    CATEGORY_POLICIES = {
        "book": {"daily_rate": Decimal("0.50"), "max_fine": Decimal("25.00"), "grace_period_days": 3},
        "media": {"daily_rate": Decimal("1.00"), "max_fine": Decimal("50.00"), "grace_period_days": 1},
        "reference": {"daily_rate": Decimal("2.00"), "max_fine": Decimal("100.00"), "grace_period_days": 0},
        "equipment": {"daily_rate": Decimal("5.00"), "max_fine": Decimal("200.00"), "grace_period_days": 0},
    }

    def __init__(self, custom_policies: Optional[Dict[str, Dict[str, Any]]] = None):
        self.policies = self.CATEGORY_POLICIES.copy()
        if custom_policies:
            for cat, policy in custom_policies.items():
                if cat in self.policies:
                    self.policies[cat].update(policy)
                else:
                    self.policies[cat] = {**self.DEFAULT_POLICY, **policy}

    def _parse_date(self, d: DateType) -> date:
        if isinstance(d, datetime):
            return d.date()
        if isinstance(d, date):
            return d
        if isinstance(d, str):
            return date.fromisoformat(d.strip())
        raise TypeError(f"Expected date, datetime, or ISO string, got {type(d)}")

    def calculate_fine(
        self,
        due_date: DateType,
        return_date: DateType,
        category: str = "book",
        is_member: bool = True,
        member_discount_pct: Decimal = Decimal("0.00")
    ) -> Decimal:
        """
        Calculate the overdue fine for a given item.

        :param due_date: The date the item was due back.
        :param return_date: The date the item was actually returned.
        :param category: Item category (e.g., 'book', 'media', 'reference', 'equipment').
        :param is_member: Whether the borrower is a library member.
        :param member_discount_pct: Percentage discount for members (0 to 100).
        :return: Total calculated fine as a Decimal rounded to 2 decimal places.
        """
        d_due = self._parse_date(due_date)
        d_ret = self._parse_date(return_date)

        if d_ret <= d_due:
            return Decimal("0.00")

        policy = self.policies.get(category.lower(), self.DEFAULT_POLICY)
        days_overdue = (d_ret - d_due).days

        grace_period = policy.get("grace_period_days", 0)
        if days_overdue <= grace_period:
            return Decimal("0.00")

        effective_days = days_overdue - grace_period
        daily_rate = Decimal(str(policy.get("daily_rate", self.DEFAULT_POLICY["daily_rate"])))
        max_fine = Decimal(str(policy.get("max_fine", self.DEFAULT_POLICY["max_fine"])))
        flat_fee = Decimal(str(policy.get("flat_fee", self.DEFAULT_POLICY["flat_fee"])))

        fine = flat_fee + (daily_rate * effective_days)

        if not is_member:
            # Non-members might have a surcharge or no discount; apply policy if needed
            pass

        if member_discount_pct > 0 and is_member:
            discount = fine * (member_discount_pct / Decimal("100.00"))
            fine -= discount

        if max_fine is not None and fine > max_fine:
            fine = max_fine

        return fine.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)