---
name: IPO Exit Scenarios
description: Compare conservative IPO position-sizing and exit scenarios using user capital and explicit price/cost assumptions.
---

Read `../../../AGENTS.md`, `../../../docs/USAGE.md` and
`../../../docs/KNOWN_LIMITATIONS.md` first.
No broker access, automatic order execution, profit guarantee or probability claim.

1. Ask for available capital, maximum allocation/loss fractions, lot size, entry
   assumption, stop assumption and estimated total round-trip cost. Confirm the
   issuer is an eligible Mainboard company IPO before relating results to it.
2. Keep capital variable. Never invent a portfolio size or risk budget.
3. Run the `size` CLI with decimal strings. A hypothetical stop is not a guaranteed
   maximum loss; consider gap, liquidity and allocation uncertainty explicitly.
4. Obtain user-supplied or properly sourced timestamped observations. Distinguish
   real evidence from hypothetical paths. Do not fabricate historical performance.
5. Define target/stop/trailing fractions before reviewing evaluation outcomes.
   Targets may vary with new assumptions, but Phase 1 has no validated optimiser.
6. Run `compare-exits`. Compare first observation, end of window, target/stop and
   trailing stop on the same path, quantity and cost assumptions.
7. Report observed trigger prices, net scenario P&L, gaps and limitations. Never
   label the hindsight-best path strategy a validated recommendation.
8. Automatic research/exit alerts are not implemented. Do not claim a reminder
   was scheduled. Manual trading decisions and execution remain with the user.

Future historical testing must use point-in-time evidence, withdrawn/delisted
offers, corporate actions, proper costs and time-separated out-of-sample windows.
