"""
Masonry Layout Calculator in Python for Lateralus standard library / contrib.
Calculates item coordinates and container dimensions for a masonry (waterfall) grid layout.
"""

from dataclasses import dataclass
from typing import List, Tuple, Optional, Any


@dataclass
class MasonryItem:
    id: str
    width: float
    height: float
    data: Optional[Any] = None


@dataclass
class MasonryPosition:
    id: str
    x: float
    y: float
    width: float
    height: float
    column: int


@dataclass
class MasonryResult:
    positions: List[MasonryPosition]
    total_width: float
    total_height: float


class MasonryCalculator:
    """Calculates masonry layouts (waterfall grid) for items of varying heights."""

    def __init__(
        self,
        container_width: float,
        num_columns: int,
        column_gap: float = 0.0,
        row_gap: float = 0.0,
        padding: float = 0.0
    ):
        if num_columns <= 0:
            raise ValueError("Number of columns must be greater than 0")
        if container_width <= 0:
            raise ValueError("Container width must be greater than 0")

        self.container_width = container_width
        self.num_columns = num_columns
        self.column_gap = column_gap
        self.row_gap = row_gap
        self.padding = padding

        # Calculate usable width and column width
        available_width = container_width - (2 * padding)
        total_gaps_width = column_gap * (num_columns - 1)
        if available_width <= total_gaps_width:
            raise ValueError("Container width too small for specified columns and gaps")

        self.column_width = (available_width - total_gaps_width) / num_columns

    def calculate(self, items: List[MasonryItem]) -> MasonryResult:
        """Compute the positions for a list of masonry items."""
        column_heights = [self.padding] * self.num_columns
        positions: List[MasonryPosition] = []

        for item in items:
            # Find the shortest column
            min_height = float('inf')
            target_col = 0
            for i, h in enumerate(column_heights):
                if h < min_height:
                    min_height = h
                    target_col = i

            # Calculate item x and y
            x = self.padding + target_col * (self.column_width + self.column_gap)
            y = min_height

            # Scale item height if item width differs from column_width
            # (assuming proportional scaling if item width is specified, otherwise use column_width)
            effective_width = self.column_width
            effective_height = item.height
            if item.width > 0 and item.width != effective_width:
                scale = effective_width / item.width
                effective_height = item.height * scale

            positions.append(
                MasonryPosition(
                    id=item.id,
                    x=x,
                    y=y,
                    width=effective_width,
                    height=effective_height,
                    column=target_col
                )
            )

            # Update column height
            column_heights[target_col] = y + effective_height + self.row_gap

        # Total height is the maximum column height (minus the last row gap if items exist)
        if column_heights:
            max_height = max(column_heights) - (self.row_gap if items else 0.0) + self.padding
        else:
            max_height = self.padding * 2

        return MasonryResult(
            positions=positions,
            total_width=self.container_width,
            total_height=max_height
        )


def calculate_masonry_layout(
    container_width: float,
    num_columns: int,
    items: List[Tuple[str, float, float]],
    column_gap: float = 0.0,
    row_gap: float = 0.0,
    padding: float = 0.0
) -> MasonryResult:
    """Convenience helper taking items as tuples of (id, width, height)."""
    masonry_items = [
        MasonryItem(id=item[0], width=item[1], height=item[2])
        for item in items
    ]
    calc = MasonryCalculator(
        container_width=container_width,
        num_columns=num_columns,
        column_gap=column_gap,
        row_gap=row_gap,
        padding=padding
    )
    return calc.calculate(masonry_items)