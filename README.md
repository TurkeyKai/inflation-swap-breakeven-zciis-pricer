# Zero-Coupon Inflation Swap (ZCIIS) & Breakeven Curve Engine

[![CI](https://github.com/TurkeyKai/inflation-swap-breakeven-zciis-pricer/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/inflation-swap-breakeven-zciis-pricer/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **ZCIIS Pricing, Fisher Real Yields (TIPS/RRB), Projected CPI Index, IE01 Sensitivity & Local LM Studio Brief (English + 中文详解)**  
> Pure-Python macro inflation derivatives library valuing **Zero-Coupon Inflation-Indexed Swaps (ZCIIS)**, decomposing Nominal zero curves into **Breakeven CPI** and **Implied Real Yields** via the exact Fisher equation, computing **IE01** inflation sensitivity, warm SVG curves, and local **LM Studio** desk briefs.  
> 零第三方依赖零息通胀互换（ZCIIS）与盈亏平衡通胀曲线引擎：通过精确费雪方程拆解名义曲线、隐含实际利率与预期 CPI 路径，计算 ZCIIS 估值与通胀基点价值（IE01），并接入本地 LM Studio 宏观通胀交易台简报。

---

## Core Formulas | 核心通胀互换公式

$$\text{NPV}_{\text{Rec CPI}} = N \cdot P(0, T)\Big[(1 + \pi_{\text{mkt}})^T - (1 + K)^T\Big], \qquad 1 + r_{\text{real}} = \frac{1 + r_{\text{nom}}}{1 + \pi_{\text{mkt}}}$$

---

## Beginner-Friendly Step-by-Step Guide (EN + 中文详解)

1. **Step 1 — Separate Nominal Yield into Real Yield + Breakeven CPI (拆解名义收益率与实际收益率)**  
   Using the exact Fisher relation, extract the TIPS/Real Return Bond yield curve and implied forward CPI path across 1Y–30Y tenors.
2. **Step 2 — Value a 10Y ZCIIS & Measure IE01 (`price_zciis`) (定价 10 年期零息通胀互换与 IE01)**  
   Quantify the exact dollar P&L for a +1 bp move in market breakeven inflation to hedge CPI-indexed pension or insurance liabilities.
3. **Step 3 — Run CLI, SVG Chart & Local LM Studio Brief (生成曲线图与宏观简报)**
   ```bash
   PYTHONPATH=src python3 -m inflation_swap --strike 0.0235 --lm-studio --report docs/sample_report.html
   PYTHONPATH=src python3 -m unittest discover -s tests -v
   ```
