"""CLI entrypoint for Zero-Coupon Inflation Swap & Breakeven Curve Engine."""

from __future__ import annotations

import argparse
from typing import Sequence

from .engine import build_inflation_curve, sample_inflation_market
from .lm_studio import generate_inflation_desk_memo
from .report import render_inflation_report_html


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="inflation-swap", description="ZCIIS & Breakeven Inflation Curve Engine.")
    parser.add_argument("--strike", type=float, default=0.0235)
    parser.add_argument("--notional", type=float, default=10_000_000.0)
    parser.add_argument("--report", default=None)
    parser.add_argument("--lm-studio", action="store_true")
    parser.add_argument("--lm-studio-url", default="http://localhost:1234/v1")
    parser.add_argument("--model", default="local-model")
    args = parser.parse_args(argv)

    t, nom, be = sample_inflation_market()
    rep = build_inflation_curve(t, nom, be, zciis_strike=args.strike, notional=args.notional)
    z = rep.benchmark_zciis
    print(
        f"ZCIIS ({z.tenor_years:.0f}Y): Breakeven={z.market_breakeven_rate:.2%}, "
        f"NPV=${z.npv_receive_inflation:+,.0f}, IE01=${z.ie01:+,.0f}, 2s10sSlope={rep.curve_slope_2s10s_bps:+.1f} bps"
    )
    if args.lm_studio:
        memo = generate_inflation_desk_memo(rep, base_url=args.lm_studio_url, model=args.model)
        print(f"\n[{memo.source} | {memo.model}]\n{memo.memo}")
    if args.report:
        render_inflation_report_html(rep, args.report)
    return 0
