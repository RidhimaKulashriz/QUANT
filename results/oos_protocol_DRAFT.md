# Prospective out-of-sample protocol — DRAFT, not locked

Status: DRAFT. The thresholds and the primary candidate below are proposals. They are NOT locked until the user approves them. Once approved, lock this file (hash it into `results/freeze_manifest.json` or a later manifest) before any new out-of-sample data is seen.

## 1. What is frozen
- Code, config, dependency pins and data snapshot: see `results/freeze_manifest.json` (tree hash, data checksum).
- No rule, parameter or universe change while the test runs. Any change starts a new test with a new start date.

## 2. Earlier evidence, and why it is not a test
- The locked 252-day holdout (`results/void/holdout_run1_VOID.json`) is VOID. It was run on buggy code. It is a regression check only. No performance from it is reported as evidence.
- The development study (17 windows) was used to choose the candidate. Anything measured on it is in-sample.

## 3. Candidate and multiplicity
- Proposed primary candidate: **distance method** (best development Sharpe, the only one positive after 1× costs).
- Caveat: choosing it because it was best in development is itself a selection step. The prospective test checks whether that choice holds up. It does not validate the choice.
- Family for multiple testing: the six methods. Report all six, with the primary flagged as the single pre-stated hypothesis.

## 4. Primary metric (net of costs)
- Net-of-cost Sharpe (daily, annualised) on the prospective calendar.
- Net-of-cost total return, with a 95% confidence interval from a stationary block bootstrap.
- Benchmark-adjusted test against the Nifty 50 and against a zero-return baseline (SPA or Reality Check).

## 5. Decision thresholds — PROPOSED, needs approval
- Minimum evaluation length: enough trading days for the minimum track-record length to reach the target power. Compute it before the test starts. If not reached, extend. Do not stop early for a good result.
- Proposed pass rule: lower 95% bound of the net Sharpe above 0 at the end of the planned window, AND SPA p < 0.05 against the six-method family.
- Proposed sequential monitoring: alpha-spending (e.g. O'Brien-Fleming) so that early looks do not inflate the false-positive rate. Looks at fixed dates only.

## 6. Procedure
1. Run purged and embargoed walk-forward (or CPCV) on development data only. Compute PBO and DSR there. These are checks, not evidence.
2. Shadow / paper trading on the frozen rules, with the live daily record sealed each day (`record/`).
3. Only after step 2 and the approved thresholds: micro-live, if the user decides so.
4. Report confidence intervals and benchmark-adjusted tests in full, whatever the result.

## 7. Start and end
- Start date: ______ (set when the protocol is approved and the code is frozen).
- End date: ______ (set from the minimum track-record calculation).
