import math
from datetime import datetime, timedelta

def calculate_detention_billing(
    arrival_time: datetime,
    departure_time: datetime,
    free_minutes: int = 120,
    rate_per_block: float = 25.0,
    block_minutes: int = 15
) -> dict:
    """
    Calculates truck detention billing in 15-minute blocks.

    Args:
        arrival_time (datetime): When the truck arrived at the facility.
        departure_time (datetime): When the truck departed from the facility.
        free_minutes (int): Allowed free time before detention charges begin (default 120 mins).
        rate_per_block (float): Cost per billing block (default $25.0).
        block_minutes (int): Size of the billing block in minutes (default 15 mins).

    Returns:
        dict: A dictionary containing total duration, billable detention duration,
              number of chargeable blocks, and total detention fee.
    """
    if departure_time <= arrival_time:
        return {
            "total_duration_minutes": 0.0,
            "detention_duration_minutes": 0.0,
            "chargeable_blocks": 0,
            "total_fee": 0.0
        }

    total_duration = departure_time - arrival_time
    total_duration_minutes = total_duration.total_seconds() / 60.0

    detention_duration_minutes = max(0.0, total_duration_minutes - free_minutes)

    if detention_duration_minutes <= 0:
        chargeable_blocks = 0
    else:
        # Round up to the next full block (ceiling division)
        chargeable_blocks = math.ceil(detention_duration_minutes / block_minutes)

    total_fee = chargeable_blocks * rate_per_block

    return {
        "total_duration_minutes": total_duration_minutes,
        "detention_duration_minutes": detention_duration_minutes,
        "chargeable_blocks": chargeable_blocks,
        "total_fee": total_fee
    }