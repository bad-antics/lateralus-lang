"""Python reference implementation for Trading Volume Imbalance Calculator."""


def calculate_imbalances(buy_volumes, sell_volumes):
    """Calculate volume imbalances (buy - sell) for each period."""
    return [buy - sell for buy, sell in zip(buy_volumes, sell_volumes)]


def calculate_cumulative_imbalance(imbalances):
    """Calculate cumulative sum of imbalances."""
    cumulative = []
    total = 0
    for imb in imbalances:
        total += imb
        cumulative.append(total)
    return cumulative


def calculate_imbalance_ratios(buy_volumes, sell_volumes):
    """Calculate buy volume ratio (buy / total) for each period."""
    ratios = []
    for buy, sell in zip(buy_volumes, sell_volumes):
        total = buy + sell
        ratio = buy / total if total > 0 else 0.0
        ratios.append(ratio)
    return ratios


def find_max_imbalance(imbalances):
    """Find maximum imbalance value."""
    return max(imbalances) if imbalances else 0


def find_min_imbalance(imbalances):
    """Find minimum imbalance value."""
    return min(imbalances) if imbalances else 0


def sum_list(values):
    """Sum all values in a list."""
    return sum(values)


def generate_trading_data(periods=100):
    """Generate deterministic synthetic trading data."""
    buy_volumes = []
    sell_volumes = []
    for i in range(periods):
        # Deterministic pattern matching Lateralus implementation
        buy = 1000 + (i * 17) % 500
        sell = 1000 + (i * 23) % 500
        buy_volumes.append(buy)
        sell_volumes.append(sell)
    return buy_volumes, sell_volumes


def main():
    """Main function - matches Lateralus implementation exactly."""
    # Generate deterministic synthetic trading data (100 periods)
    buy_volumes, sell_volumes = generate_trading_data(100)
    
    # Calculate all metrics
    imbalances = calculate_imbalances(buy_volumes, sell_volumes)
    cumulative = calculate_cumulative_imbalance(imbalances)
    ratios = calculate_imbalance_ratios(buy_volumes, sell_volumes)
    
    # Summary statistics
    max_imb = find_max_imbalance(imbalances)
    min_imb = find_min_imbalance(imbalances)
    total_buy = sum_list(buy_volumes)
    total_sell = sum_list(sell_volumes)
    final_cumulative = cumulative[-1]
    
    # Output checksum (sum of key metrics for verification)
    checksum = max_imb + min_imb + total_buy + total_sell + final_cumulative
    print(checksum)


if __name__ == "__main__":
    main()
