"""
Python port for replaying daily stockouts across warehouses in the Lateralus simulation framework.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple


@dataclass
class InventoryTransaction:
    warehouse_id: str
    sku: str
    date: date
    quantity_change: int  # Positive for restock, negative for fulfillment


@dataclass
class StockoutEvent:
    warehouse_id: str
    sku: str
    date: date
    deficit: int


@dataclass
class WarehouseDayState:
    warehouse_id: str
    sku: str
    date: date
    opening_stock: int
    restock: int
    fulfilled: int
    closing_stock: int
    is_stockout: bool
    deficit: int


class WarehouseStockoutReplayer:
    """Replays daily transactions across warehouses to compute stock levels and detect stockouts."""

    def __init__(self, initial_stock: Optional[Dict[Tuple[str, str], int]] = None):
        # Key: (warehouse_id, sku) -> current stock level
        self._stock: Dict[Tuple[str, str], int] = initial_stock.copy() if initial_stock else {}

    def set_stock(self, warehouse_id: str, sku: str, quantity: int) -> None:
        self._stock[(warehouse_id, sku)] = quantity

    def replay_day(
        self, target_date: date, transactions: List[InventoryTransaction]
    ) -> List[WarehouseDayState]:
        """Replays a batch of transactions for a specific date and returns warehouse states."""
        # Sort transactions or group by (warehouse_id, sku)
        tx_by_item: Dict[Tuple[str, str], List[InventoryTransaction]] = {}
        for tx in transactions:
            if tx.date != target_date:
                continue
            key = (tx.warehouse_id, tx.sku)
            tx_by_item.setdefault(key, []).append(tx)

        states: List[WarehouseDayState] = []

        # Process all items we know about or that have transactions
        all_keys = set(self._stock.keys()).union(tx_by_item.keys())

        for warehouse_id, sku in sorted(all_keys):
            key = (warehouse_id, sku)
            opening = self._stock.get(key, 0)
            
            restock_total = 0
            fulfilled_total = 0

            item_txs = tx_by_item.get(key, [])
            for tx in item_txs:
                if tx.quantity_change >= 0:
                    restock_total += tx.quantity_change
                else:
                    fulfilled_total += abs(tx.quantity_change)

            closing_unbounded = opening + restock_total - fulfilled_total
            closing_stock = max(0, closing_unbounded)
            
            is_stockout = closing_unbounded < 0
            deficit = abs(closing_unbounded) if is_stockout else 0

            # Update persistent stock level
            self._stock[key] = closing_stock

            states.append(
                WarehouseDayState(
                    warehouse_id=warehouse_id,
                    sku=sku,
                    date=target_date,
                    opening_stock=opening,
                    restock=restock_total,
                    fulfilled=fulfilled_total,
                    closing_stock=closing_stock,
                    is_stockout=is_stockout,
                    deficit=deficit,
                )
            )

        return states

    def replay_period(
        self, start_date: date, end_date: date, transactions: List[InventoryTransaction]
    ) -> List[WarehouseDayState]:
        """Replays transactions across a date range day-by-day in chronological order."""
        # Sort transactions chronologically
        sorted_txs = sorted(transactions, key=lambda t: t.date)
        
        # Group by date
        by_date: Dict[date, List[InventoryTransaction]] = {}
        for tx in sorted_txs:
            by_date.setdefault(tx.date, []).append(tx)

        all_states: List[WarehouseDayState] = []
        
        # Iterate through all dates between start and end (inclusive)
        current_date = start_date
        while current_date <= end_date:
            day_txs = by_date.get(current_date, [])
            day_states = self.replay_day(current_date, day_txs)
            all_states.extend(day_states)
            
            # Advance day
            from datetime import timedelta
            current_date += timedelta(days=1)

        return all_states


def summarize_stockouts(states: List[WarehouseDayState]) -> List[StockoutEvent]:
    """Extracts stockout events from a list of warehouse day states."""
    events = []
    for state in states:
        if state.is_stockout:
            events.append(
                StockoutEvent(
                    warehouse_id=state.warehouse_id,
                    sku=state.sku,
                    date=state.date,
                    deficit=state.deficit,
                )
            )
    return events