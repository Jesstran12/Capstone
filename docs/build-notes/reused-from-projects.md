# What the capstone reuses from Projects 1 and 2

The capstone does not recalculate what Projects 1 and 2 already built. It imports their code unchanged and reads
their data. This page lists every part it reuses, where the part comes from, and where the capstone uses it.
Anything changed for the capstone is labelled **changed** and explained. Anything not listed here was built for
the capstone.

- **Project 1:** NVIDIA (NVDA) pro-forma valuation workbench, FIN 43900, Fall 2026. Original repository:
  <https://github.com/Jesstran12/NVDIA-Research>. In this repository: [`corporate/`](../../corporate/).
- **Project 2:** Riverbend Reserve, a mandate-checked portfolio process, FIN 43900, Fall 2026. Original
  repository: <https://github.com/Jesstran12/Portfolio-Project2->. In this repository: [`investment/`](../../investment/).

The engines are imported from those folders, and no line of either engine is edited
(`python -m pytest -q corporate/tests investment/tests` still passes).

## From Project 1 (corporate/)

| Reused | Source | Used in the capstone for | As-is or changed |
|---|---|---|---|
| Three-statement engine and FCFF DCF | `corporate/engine.py`, `corporate/proforma.py` | NVDA value per share | As-is |
| NVDA valuation: value per share low / base / high, WACC, cost of equity, terminal growth | `corporate/analysis.py` `run_analysis()` | `src/integration.py` `corporate()`, `nvda_handoff()`: NVDA's implied return, which replaces NVDA's slice of VTI | **Changed** in two stated repairs, both outside P1's code: the risk-free rate is aligned with Project 2's DGS10 date (`ALIGN_RISK_FREE`), and the terminal reinvestment is set to g / RONIC (`ALIGN_TERMINAL`, repair R1). Both are documented in [validation-and-ai-use.md](../validation-and-ai-use.md) |
| Project 1's valuation engine, run with event inputs | `corporate/engine.py` `valuation`, `wacc_inputs`, `BASE_INPUTS`, `MARKET` | Event lab (`src/event_lab.py`): NVIDIA's WACC components and five pro-forma years before and after an event | As-is: only its inputs change; the cost-of-debt shift is passed through a temporary wrapper around `bridge_for`, the engine file is not edited |
| NVDA price history and the valuation date | `corporate/src/beta_prices/` | NVDA's historical return over P2's months | As-is |
| Holding period (three to five years) | Project 1's decision table | `HORIZON_YEARS = 5` in `src/integration.py` | As-is |

## From Project 2 (investment/)

| Reused | Source | Used in the capstone for | As-is or changed |
|---|---|---|---|
| Client and mandate: Riverbend Scholarship Reserve, $5m, 4% payout, 2.5% inflation, rules M1–M7 (objective 6.5%, reserve ≥ 4%, equity ≤ 70%, loss limit 10%) | `investment/client_mandate.py` (`RULES`, `SPENDING_RATE`, `UNIVERSE`) | Every mandate check: Decision, Morning Book, What-if lab, AI analyst, Projection (payout and objective path) | As-is. The AI analyst adds two rules of its own for stocks (a stock counts as equity; S1, no stock above 10%), labelled as the capstone's |
| Fund prices: monthly closes of BIL, IEF, LQD, VTI and VXUS (58 months) | `investment/prices.csv` | Base estimates; VXUS dividend yield (`src/fund_forward.py`); stock betas against VTI (`src/stock_valuation.py`) | As-is (extended with later closes only in the capstone's own `data/market/`) |
| Return, risk and covariance estimates | `investment/process.py` `validate_rows`, `complete_rows`, `estimate`, `estimate_from_monthly`, `with_returns` | `src/integration.py` `base_estimates()`, `src/ai_analyst.py` `estimates()`, `src/projection.py` | As-is. The capstone replaces individual return estimates (VTI via the desk's look-through, VXUS forward, stocks at their implied return) and says so on screen |
| Portfolio maths and loss measures | `investment/portfolio.py` (`expected_return`, `volatility`), `client_mandate.py` (`loss_estimate_95`, `worst_12_month_return`) | Every portfolio measured in the app | As-is |
| Mandate search and verdict | `investment/process.py` `constrained_portfolio`, `judge` | Decision tab, What-if lab, Morning Book. The AI analyst runs its own search with the same rules plus stocks | As-is |
| Project 2's portfolio, BIL 65 / VTI 20 / VXUS 15 | Project 2's decision | The held portfolio (decision: defer) and the AI analyst's starting portfolio | As-is |
| Trading cost 0.10% and rebalancing turnover | `investment/process.py` `TRADE_COST`, `rebalance_turnover` | Projection tab: cost of yearly rebalancing; trade ticket | As-is |
| DGS10 timing signal | `investment/signal_rule.py` | Shared-rate test in `src/integration.py` | Repaired (2026-12-10): the placebo shuffles only months known by 2026-09-30, as Project 2's feedback found (69.4% → 71.0%); the rule, holdout and rate are unchanged |

## Built for the capstone (not from either project)

The stock desk and look-through valuation (`src/stock_valuation.py`), the guarded GenAI layer (`src/ai_desk.py`,
`src/ai_triggers.py`, `src/ai_analyst.py`), the Morning Book, the What-if lab, VXUS's forward return
(`src/fund_forward.py`), the projection bands (`src/projection.py`) and the fund expense ratios, which are
approximate published figures entered for the capstone.
