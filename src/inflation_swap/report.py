"""Warm editorial HTML + inline SVG report for Nominal, Real & Breakeven Inflation Curves."""

from __future__ import annotations

from pathlib import Path

from .engine import InflationDeskReport


def render_inflation_report_html(rep: InflationDeskReport, output_path: str | Path) -> str:
    """Render standalone warm HTML/SVG Nominal vs Real vs Breakeven curve dashboard."""
    w, h = 760, 270
    pad_l, pad_r, pad_t, pad_b = 64, 34, 36, 42
    all_r = [v * 100.0 for p in rep.curve for v in (p.nominal_zero_rate, p.zciis_breakeven_rate, p.implied_real_rate)]
    lo, hi = min(all_r) - 0.3, max(all_r) + 0.3
    span = max(0.5, hi - lo)
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b
    n = len(rep.curve)

    def _xy(i: int, r_pct: float) -> tuple[float, float]:
        x = pad_l + (i / max(1, n - 1)) * plot_w
        y = pad_t + plot_h * (1.0 - (r_pct - lo) / span)
        return x, y

    nom_pts = " ".join(f"{_xy(i, p.nominal_zero_rate*100.0)[0]:.1f},{_xy(i, p.nominal_zero_rate*100.0)[1]:.1f}" for i, p in enumerate(rep.curve))
    be_pts = " ".join(f"{_xy(i, p.zciis_breakeven_rate*100.0)[0]:.1f},{_xy(i, p.zciis_breakeven_rate*100.0)[1]:.1f}" for i, p in enumerate(rep.curve))
    rl_pts = " ".join(f"{_xy(i, p.implied_real_rate*100.0)[0]:.1f},{_xy(i, p.implied_real_rate*100.0)[1]:.1f}" for i, p in enumerate(rep.curve))
    x_lbls = "".join(
        f'<text x="{_xy(i, lo)[0]:.1f}" y="{h - 14}" text-anchor="middle" font-size="11" fill="#7c5a44">{p.tenor_years:.0f}Y</text>'
        for i, p in enumerate(rep.curve)
    )
    rows = "\n".join(
        f"<tr><td>{p.tenor_years:.0f}Y</td><td>{p.nominal_zero_rate:.2%}</td><td>{p.zciis_breakeven_rate:.2%}</td>"
        f"<td>{p.implied_real_rate:.2%}</td><td>{p.forward_1y_inflation:.2%}</td><td>{p.projected_cpi_index:.2f}</td></tr>"
        for p in rep.curve
    )
    z = rep.benchmark_zciis
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Inflation Swap (ZCIIS) &amp; Real Yield Curve Report</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#fffaf4;color:#3d2b1f;max-width:860px;margin:32px auto;padding:0 20px}}
.card{{background:#fffdf9;border:1px solid #efd8c2;border-radius:14px;padding:22px;margin-bottom:20px}}
h1{{color:#7c2d12;margin:0 0 6px}} .sub{{color:#7c5a44;font-size:14px}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0}}
.kpi{{background:#fff5ea;border:1px solid #f3d5b5;border-radius:10px;padding:12px}}
.kpi b{{display:block;font-size:19px;color:#9a3412}} .kpi span{{font-size:12px;color:#7c5a44}}
table{{width:100%;border-collapse:collapse;font-size:13px}} th,td{{padding:8px;border-bottom:1px solid #f1dfd0;text-align:right}}
th:first-child,td:first-child{{text-align:left}} th{{color:#7c2d12;background:#fff5ea}}
</style></head><body>
<div class="card">
<h1>Zero-Coupon Inflation Swap (ZCIIS) &amp; Real Yield Curve</h1>
<div class="sub">Base CPI: {rep.base_cpi:.1f} · Benchmark {z.tenor_years:.0f}Y ZCIIS (${z.notional:,.0f} @ {z.fixed_strike_rate:.2%})</div>
<div class="kpis">
  <div class="kpi"><span>10Y Breakeven CPI</span><b>{z.market_breakeven_rate:.2%}</b></div>
  <div class="kpi"><span>ZCIIS NPV (Rec CPI)</span><b>${z.npv_receive_inflation:+,.0f}</b></div>
  <div class="kpi"><span>Inflation IE01</span><b>${z.ie01:+,.0f}</b></div>
  <div class="kpi"><span>2s10s Breakeven Slope</span><b>{rep.curve_slope_2s10s_bps:+.1f} bps</b></div>
</div>
<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Nominal, Breakeven and Real Yield Curves">
  <rect x="0" y="0" width="{w}" height="{h}" rx="10" fill="#fffaf3" stroke="#f0d9c2"/>
  <text x="{pad_l}" y="22" font-size="12" font-weight="700" fill="#7c2d12">Nominal Zero (Dark) · Breakeven CPI (Orange) · Implied Real Yield (Green)</text>
  <polyline fill="none" stroke="#7c2d12" stroke-width="3" points="{nom_pts}"/>
  <polyline fill="none" stroke="#ea580c" stroke-width="2.5" stroke-dasharray="6,4" points="{be_pts}"/>
  <polyline fill="none" stroke="#15803d" stroke-width="3" points="{rl_pts}"/>
  {x_lbls}
</svg>
</div>
<div class="card">
<table><thead><tr><th>Tenor</th><th>Nominal Zero</th><th>ZCIIS Breakeven</th><th>Real Yield</th><th>Fwd Inflation</th><th>Proj CPI</th></tr></thead>
<tbody>{rows}</tbody></table>
</div></body></html>"""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return html
