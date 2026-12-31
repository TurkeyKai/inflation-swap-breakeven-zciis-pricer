"""Unit tests for Zero-Coupon Inflation Swap & Breakeven Curve Engine."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from inflation_swap import (
    build_inflation_curve,
    generate_inflation_desk_memo,
    price_zciis,
    render_inflation_report_html,
    sample_inflation_market,
)
from inflation_swap.cli import main as cli_main


class TestInflationSwap(unittest.TestCase):
    def test_at_market_zciis_has_zero_npv(self) -> None:
        z = price_zciis(10_000_000.0, 10.0, fixed_strike_rate=0.025, market_breakeven_rate=0.025, nominal_zero_rate=0.044)
        self.assertAlmostEqual(z.npv_receive_inflation, 0.0, places=2)
        self.assertGreater(z.ie01, 0.0)

    def test_higher_market_breakeven_raises_receive_inflation_npv(self) -> None:
        z1 = price_zciis(10_000_000.0, 10.0, 0.023, 0.024, 0.044)
        z2 = price_zciis(10_000_000.0, 10.0, 0.023, 0.028, 0.044)
        self.assertGreater(z2.npv_receive_inflation, z1.npv_receive_inflation)

    def test_exact_fisher_equation_holds_across_curve(self) -> None:
        t, nom, be = sample_inflation_market()
        rep = build_inflation_curve(t, nom, be)
        for p in rep.curve:
            lhs = (1.0 + p.implied_real_rate) * (1.0 + p.zciis_breakeven_rate)
            self.assertAlmostEqual(lhs, 1.0 + p.nominal_zero_rate, places=4)

    def test_projected_cpi_strictly_increases_under_positive_inflation(self) -> None:
        t, nom, be = sample_inflation_market()
        rep = build_inflation_curve(t, nom, be, base_cpi=300.0)
        cpis = [p.projected_cpi_index for p in rep.curve]
        self.assertEqual(cpis, sorted(cpis))
        self.assertGreater(cpis[-1], 300.0)

    def test_ie01_increases_with_longer_tenor(self) -> None:
        z2 = price_zciis(10_000_000.0, 2.0, 0.024, 0.024, 0.042)
        z10 = price_zciis(10_000_000.0, 10.0, 0.024, 0.024, 0.044)
        self.assertGreater(z10.ie01, z2.ie01)

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            build_inflation_curve([2.0, 1.0], [0.04, 0.04], [0.02, 0.02])

    def test_lm_studio_live_mock_and_offline_fallback(self) -> None:
        t, nom, be = sample_inflation_market()
        rep = build_inflation_curve(t, nom, be)
        fake = MagicMock()
        fake.__enter__.return_value = fake
        fake.read.return_value = json.dumps(
            {"model": "qwen2.5-14b", "choices": [{"message": {"content": "Long 10Y ZCIIS hedges pension CPI indexing."}}]}
        ).encode("utf-8")
        with patch("urllib.request.urlopen", return_value=fake):
            live = generate_inflation_desk_memo(rep)
        self.assertEqual(live.source, "lm_studio")
        self.assertIn("ZCIIS", live.memo)
        with patch("urllib.request.urlopen", side_effect=OSError("offline")):
            off = generate_inflation_desk_memo(rep, base_url="http://127.0.0.1:9/v1")
        self.assertEqual(off.source, "offline_fallback")
        self.assertIn("IE01", off.memo)

    def test_report_and_cli_with_lm_studio(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "inf.html"
            with patch("urllib.request.urlopen", side_effect=OSError("offline")):
                rc = cli_main(["--lm-studio", "--report", str(out)])
            self.assertEqual(rc, 0)
            html = out.read_text(encoding="utf-8")
            self.assertIn("<svg", html)
            self.assertIn("Breakeven", html)


if __name__ == "__main__":
    unittest.main()
