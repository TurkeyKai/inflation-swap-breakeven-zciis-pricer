"""Zero-dependency local LM Studio Macro Inflation & ZCIIS Desk Memo."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from .engine import InflationDeskReport


@dataclass(frozen=True)
class InflationDeskMemo:
    """Structured Inflation Trading Desk memo from local LM Studio or offline fallback."""

    source: str
    model: str
    memo: str


def _offline_fallback(rep: InflationDeskReport) -> str:
    z = rep.benchmark_zciis
    p10 = next((p for p in rep.curve if abs(p.tenor_years - z.tenor_years) < 0.1), rep.curve[-1])
    shape = "INVERTED (front-end CPI pressure expected to normalize)" if rep.curve_slope_2s10s_bps < 0 else "UPWARD-SLOPING"
    return (
        f"Macro Inflation & ZCIIS Desk Brief (Deterministic Offline Fallback) — Curve {shape}\n"
        f"- Benchmark {z.tenor_years:.0f}Y Curve: Nominal={p10.nominal_zero_rate:.2%}, Breakeven={p10.zciis_breakeven_rate:.2%}, "
        f"Implied Real Yield={p10.implied_real_rate:.2%} (2s10s Breakeven Slope={rep.curve_slope_2s10s_bps:+.1f} bps).\n"
        f"- ZCIIS Valuation (${z.notional:,.0f} Receive Inflation @ {z.fixed_strike_rate:.2%}): "
        f"NPV=${z.npv_receive_inflation:+,.0f}, IE01=${z.ie01:+,.0f} per +1 bp breakeven move.\n"
        f"- Projected CPI: {rep.base_cpi:.1f} -> {p10.projected_cpi_index:.1f} over {z.tenor_years:.0f}Y.\n"
        f"- ALM Note: Pension & life insurers with CPI-indexed liabilities can hedge inflation beta cleanly via long ZCIIS or RRB/TIPS."
    )


def generate_inflation_desk_memo(
    rep: InflationDeskReport,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 15.0,
) -> InflationDeskMemo:
    """Query local LM Studio for an inflation swap & real-yield desk brief."""
    url = base_url.rstrip("/") + "/chat/completions"
    z = rep.benchmark_zciis
    prompt = (
        "You are a Macro Inflation Swaps & TIPS Desk Strategist. Give a concise 4-bullet trading & ALM hedging brief:\n"
        f"Benchmark {z.tenor_years:.0f}Y ZCIIS Strike={z.fixed_strike_rate:.2%}, Market Breakeven={z.market_breakeven_rate:.2%}\n"
        f"NPV=${z.npv_receive_inflation:+,.0f}, IE01=${z.ie01:+,.0f}, 2s10s Breakeven Slope={rep.curve_slope_2s10s_bps:+.1f} bps"
    )
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": "You are a senior Macro Inflation & Rates Desk Strategist."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 350,
        }
    ).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"].strip()
        return InflationDeskMemo(source="lm_studio", model=data.get("model", model), memo=content)
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError):
        return InflationDeskMemo(source="offline_fallback", model="deterministic-inflation", memo=_offline_fallback(rep))
