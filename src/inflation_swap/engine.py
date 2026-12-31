"""Pure-Python ZCIIS, YoY Inflation Swap, Fisher Real Yield & IE01 Engine."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class InflationCurvePoint:
    """Single maturity point on the Nominal, Real (TIPS), and Breakeven Inflation curve."""

    tenor_years: float
    nominal_zero_rate: float
    zciis_breakeven_rate: float
    implied_real_rate: float     # Exact Fisher: (1 + r_nom) / (1 + pi) - 1
    projected_cpi_index: float
    forward_1y_inflation: float


@dataclass(frozen=True)
class ZCIISValuation:
    """Zero-Coupon Inflation-Indexed Swap (ZCIIS) MTM & IE01 valuation."""

    tenor_years: float
    notional: float
    fixed_strike_rate: float
    market_breakeven_rate: float
    discount_factor: float
    fixed_leg_pv: float
    inflation_leg_pv: float
    npv_receive_inflation: float
    ie01: float                  # Dollar P&L for +1 bp upward shift in breakeven inflation


@dataclass(frozen=True)
class InflationDeskReport:
    """Complete inflation curve + benchmark 10Y ZCIIS valuation report."""

    base_cpi: float
    curve: list[InflationCurvePoint]
    benchmark_zciis: ZCIISValuation
    curve_slope_2s10s_bps: float


def price_zciis(
    notional: float,
    tenor_years: float,
    fixed_strike_rate: float,
    market_breakeven_rate: float,
    nominal_zero_rate: float,
) -> ZCIISValuation:
    """Value a Zero-Coupon Inflation-Indexed Swap (Receive CPI / Pay Fixed)."""
    if notional <= 0 or tenor_years <= 0:
        raise ValueError("notional and tenor_years must be strictly positive.")
    df = math.exp(-nominal_zero_rate * tenor_years)

    def _npv(mkt_pi: float) -> tuple[float, float, float]:
        fix_pv = notional * ((1.0 + fixed_strike_rate) ** tenor_years - 1.0) * df
        inf_pv = notional * ((1.0 + mkt_pi) ** tenor_years - 1.0) * df
        return fix_pv, inf_pv, inf_pv - fix_pv

    fix_pv, inf_pv, npv = _npv(market_breakeven_rate)
    _, _, npv_up = _npv(market_breakeven_rate + 0.0001)
    _, _, npv_dn = _npv(market_breakeven_rate - 0.0001)
    ie01 = 0.5 * (npv_up - npv_dn)

    return ZCIISValuation(
        tenor_years=tenor_years,
        notional=notional,
        fixed_strike_rate=fixed_strike_rate,
        market_breakeven_rate=market_breakeven_rate,
        discount_factor=round(df, 6),
        fixed_leg_pv=round(fix_pv, 2),
        inflation_leg_pv=round(inf_pv, 2),
        npv_receive_inflation=round(npv, 2),
        ie01=round(ie01, 2),
    )


def build_inflation_curve(
    tenors: Sequence[float],
    nominal_rates: Sequence[float],
    breakeven_rates: Sequence[float],
    base_cpi: float = 315.0,
    zciis_strike: float = 0.0235,
    notional: float = 10_000_000.0,
) -> InflationDeskReport:
    """Build Nominal/Real/Breakeven curve, projected CPI index, implied forward inflation & 10Y ZCIIS."""
    if not tenors or not (len(tenors) == len(nominal_rates) == len(breakeven_rates)):
        raise ValueError("tenors, nominal_rates, and breakeven_rates must have equal non-zero length.")
    if base_cpi <= 0:
        raise ValueError("base_cpi must be positive.")

    pts: list[InflationCurvePoint] = []
    prev_t = 0.0
    prev_cpi = base_cpi
    for t, r_nom, pi in zip(tenors, nominal_rates, breakeven_rates):
        if t <= prev_t:
            raise ValueError("Tenors must be strictly increasing and positive.")
        real = (1.0 + r_nom) / (1.0 + pi) - 1.0
        cpi_t = base_cpi * ((1.0 + pi) ** t)
        dt = t - prev_t
        fwd_inf = (cpi_t / prev_cpi) ** (1.0 / dt) - 1.0
        pts.append(
            InflationCurvePoint(
                tenor_years=t,
                nominal_zero_rate=round(r_nom, 5),
                zciis_breakeven_rate=round(pi, 5),
                implied_real_rate=round(real, 5),
                projected_cpi_index=round(cpi_t, 2),
                forward_1y_inflation=round(fwd_inf, 5),
            )
        )
        prev_t, prev_cpi = t, cpi_t

    # Pick 10Y (or last) tenor for benchmark ZCIIS valuation
    bench = next((p for p in pts if abs(p.tenor_years - 10.0) < 0.1), pts[-1])
    zciis = price_zciis(notional, bench.tenor_years, zciis_strike, bench.zciis_breakeven_rate, bench.nominal_zero_rate)
    p2 = next((p for p in pts if abs(p.tenor_years - 2.0) < 0.1), pts[0])
    slope_bps = (bench.zciis_breakeven_rate - p2.zciis_breakeven_rate) * 10_000.0

    return InflationDeskReport(
        base_cpi=base_cpi,
        curve=pts,
        benchmark_zciis=zciis,
        curve_slope_2s10s_bps=round(slope_bps, 1),
    )


def sample_inflation_market() -> tuple[list[float], list[float], list[float]]:
    """Illustrative US/Canada sovereign nominal zero & ZCIIS breakeven market quotes."""
    tenors = [1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0]
    nominals = [0.0425, 0.0410, 0.0405, 0.0412, 0.0424, 0.0440, 0.0468, 0.0465]
    breakevens = [0.0265, 0.0252, 0.0246, 0.0242, 0.0240, 0.0245, 0.0248, 0.0244]
    return tenors, nominals, breakevens
