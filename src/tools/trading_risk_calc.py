#!/usr/bin/env python3
"""
Lateralus Language Foundation — Trading Risk and Position Size Calculator
An institutional-grade Python utility for calculating trade risk parameters,
position sizing, stop-loss/take-profit targets, and expectancy metrics.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Union


class OrderType(str, Enum):
    LONG = "long"
    SHORT = "short"


class RiskModel(str, Enum):
    FIXED_AMOUNT = "fixed_amount"
    FIXED_PERCENTAGE = "fixed_percentage"
    ATR_VOLATILITY = "atr_volatility"


@dataclass
class TradeParameters:
    account_balance: float
    risk_per_trade_pct: float  # e.g., 1.0 for 1%
    entry_price: float
    stop_loss_price: Optional[float] = None
    take_profit_price: Optional[float] = None
    order_type: OrderType = OrderType.LONG
    atr: Optional[float] = None
    atr_multiplier: float = 2.0
    leverage: float = 1.0
    contract_size: float = 1.0  # For futures/options or multiplier


@dataclass
class TradeMetrics:
    order_type: OrderType
    entry_price: float
    stop_loss_price: float
    take_profit_price: Optional[float]
    risk_per_share: float
    reward_per_share: Optional[float]
    risk_reward_ratio: Optional[float]
    position_size_shares: float
    position_notional_value: float
    margin_required: float
    total_risk_amount: float
    potential_profit_amount: Optional[float]
    account_risk_percentage: float
    expectancy: Optional[float] = None


class TradingRiskCalculator:
    """Calculates position sizes, risk metrics, and reward ratios for quantitative trading."""

    @staticmethod
    def calculate(params: TradeParameters) -> TradeMetrics:
        if params.account_balance <= 0:
            raise ValueError("Account balance must be greater than zero.")
        if params.entry_price <= 0:
            raise ValueError("Entry price must be greater than zero.")

        # Determine stop loss based on model
        stop_loss = params.stop_loss_price
        if stop_loss is None and params.atr is not None:
            if params.order_type == OrderType.LONG:
                stop_loss = params.entry_price - (params.atr * params.atr_multiplier)
            else:
                stop_loss = params.entry_price + (params.atr * params.atr_multiplier)
        
        if stop_loss is None:
            raise ValueError("Either stop_loss_price or atr must be provided.")

        # Validate stop loss direction
        if params.order_type == OrderType.LONG and stop_loss >= params.entry_price:
            raise ValueError("For LONG orders, stop-loss price must be below entry price.")
        if params.order_type == OrderType.SHORT and stop_loss <= params.entry_price:
            raise ValueError("For SHORT orders, stop-loss price must be above entry price.")

        # Risk monetary calculation
        total_risk_amount = params.account_balance * (params.risk_per_trade_pct / 100.0)
        
        # Risk per share
        risk_per_share = abs(params.entry_price - stop_loss) * params.contract_size
        if risk_per_share == 0:
            raise ValueError("Risk per share cannot be zero.")

        # Position Sizing (Units / Shares)
        position_size_shares = total_risk_amount / risk_per_share

        # Notional value & Margin
        position_notional_value = position_size_shares * params.entry_price * params.contract_size
        margin_required = position_notional_value / max(params.leverage, 1.0)

        # Reward and Risk/Reward Ratio
        reward_per_share = None
        risk_reward_ratio = None
        potential_profit_amount = None

        if params.take_profit_price is not None:
            tp = params.take_profit_price
            if params.order_type == OrderType.LONG and tp <= params.entry_price:
                raise ValueError("For LONG orders, take-profit price must be above entry price.")
            if params.order_type == OrderType.SHORT and tp >= params.entry_price:
                raise ValueError("For SHORT orders, take-profit price must be below entry price.")

            reward_per_share = abs(tp - params.entry_price) * params.contract_size
            potential_profit_amount = position_size_shares * reward_per_share
            risk_reward_ratio = reward_per_share / risk_per_share

        return TradeMetrics(
            order_type=params.order_type,
            entry_price=params.entry_price,
            stop_loss_price=stop_loss,
            take_profit_price=params.take_profit_price,
            risk_per_share=risk_per_share,
            reward_per_share=reward_per_share,
            risk_reward_ratio=risk_reward_ratio,
            position_size_shares=position_size_shares,
            position_notional_value=position_notional_value,
            margin_required=margin_required,
            total_risk_amount=total_risk_amount,
            potential_profit_amount=potential_profit_amount,
            account_risk_percentage=params.risk_per_trade_pct,
        )

    @staticmethod
    def calculate_expectancy(win_probability: float, reward_to_risk_ratio: float, risk_amount: float) -> float:
        """
        Calculates mathematical trade expectancy:
        Expectancy = (Win Probability * Win Amount) - (Loss Probability * Loss Amount)
        """
        if not (0.0 <= win_probability <= 1.0):
            raise ValueError("Win probability must be between 0.0 and 1.0.")
        
        loss_probability = 1.0 - win_probability
        win_amount = reward_to_risk_ratio * risk_amount
        expectancy = (win_probability * win_amount) - (loss_probability * risk_amount)
        return expectancy


def format_report(metrics: TradeMetrics) -> str:
    lines = [
        "=" * 60,
        " LATERALUS TRADING RISK & POSITION SIZE REPORT",
        "=" * 60,
        f" Order Type              : {metrics.order_type.value.upper()}",
        f" Entry Price             : ${metrics.entry_price:,.2f}",
        f" Stop-Loss Price         : ${metrics.stop_loss_price:,.2f}",
        f" Take-Profit Price       : {f'${metrics.take_profit_price:,.2f}' if metrics.take_profit_price else 'N/A'}",
        "-" * 60,
        f" Risk Per Share          : ${metrics.risk_per_share:,.2f}",
        f" Reward Per Share        : {f'${metrics.reward_per_share:,.2f}' if metrics.reward_per_share else 'N/A'}",
        f" Risk/Reward Ratio       : {f'1 : {metrics.risk_reward_ratio:.2f}' if metrics.risk_reward_ratio else 'N/A'}",
        "-" * 60,
        f" Account Risk            : {metrics.account_risk_percentage:.2f}%",
        f" Total Capital at Risk   : ${metrics.total_risk_amount:,.2f}",
        f" Position Size (Shares)  : {metrics.position_size_shares:,.4f}",
        f" Position Notional Value : ${metrics.position_notional_value:,.2f}",
        f" Margin Required (Lev)   : ${metrics.margin_required:,.2f}",
        f" Potential Profit        : {f'${metrics.potential_profit_amount:,.2f}' if metrics.potential_profit_amount else 'N/A'}",
        "=" * 60,
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Lateralus Trading Risk and Position Size Calculator."
    )
    parser.add_argument("--balance", type=float, required=True, help="Total account balance.")
    parser.add_argument("--risk-pct", type=float, default=1.0, help="Risk percentage per trade (default: 1.0).")
    parser.add_argument("--entry", type=float, required=True, help="Entry price.")
    parser.add_argument("--stop-loss", type=float, default=None, help="Stop loss price.")
    parser.add_argument("--take-profit", type=float, default=None, help="Take profit price.")
    parser.add_argument("--type", choices=["long", "short"], default="long", help="Order type (long or short).")
    parser.add_argument("--atr", type=float, default=None, help="Average True Range for volatility-based stops.")
    parser.add_argument("--atr-mult", type=float, default=2.0, help="ATR multiplier (default: 2.0).")
    parser.add_argument("--leverage", type=float, default=1.0, help="Account/Broker leverage (default: 1.0).")
    parser.add_argument("--contract-size", type=float, default=1.0, help="Contract multiplier size.")
    parser.add_argument("--win-prob", type=float, default=None, help="Estimated win probability (0.0 to 1.0) for expectancy.")

    args = parser.parse_args()

    try:
        params = TradeParameters(
            account_balance=args.balance,
            risk_per_trade_pct=args.risk_pct,
            entry_price=args.entry,
            stop_loss_price=args.stop_loss,
            take_profit_price=args.take_profit,
            order_type=OrderType(args.type),
            atr=args.atr,
            atr_multiplier=args.atr_mult,
            leverage=args.leverage,
            contract_size=args.contract_size,
        )

        metrics = TradingRiskCalculator.calculate(params)
        print(format_report(metrics))

        if args.win_prob is not None:
            if metrics.risk_reward_ratio is None:
                print("\n[!] Warning: Take profit / Risk-reward ratio required to calculate trade expectancy.")
            else:
                exp = TradingRiskCalculator.calculate_expectancy(
                    win_probability=args.win_prob,
                    reward_to_risk_ratio=metrics.risk_reward_ratio,
                    risk_amount=metrics.total_risk_amount
                )
                print(f" Mathematical Expectancy : ${exp:,.2f} per trade")
                print("=" * 60)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())