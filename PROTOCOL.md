# Paper 6 protocol: can conformal prediction make RUL-based replacement risk-controlled?

Fixed 2026-11-30, before any quantity in this study was computed.
What was already known when this protocol was written: the point and quantile RUL predictions and the cost-tuned
policies of paper 5 (repository `rul-decision-value`), whose results are published there. No conformal score,
coverage, lower bound or risk-controlled policy had been computed on these data. Everything below is reported
whatever the results; departures will be listed in the amendment log at the end.

## Motivation
Paper 5 showed that replacement thresholds on RUL predictions must be tuned to a cost ratio, and that the resulting
number of failures is not controlled: it is whatever the tuned threshold happens to give. Operators and regulators
often state an acceptable risk instead (for example "at most 5% of units may fail before planned replacement").
Conformal prediction gives distribution-free prediction intervals, and conformal risk control gives a
distribution-free bound on an expected loss. This study asks whether they make RUL-based replacement risk-controlled.

## Questions
- Q1 Coverage. Does a one-sided split-conformal lower prediction bound for RUL reach its nominal coverage on held-out
  engines (a) over all monitored cycles, (b) in the decision region (true RUL <= 50 cycles), and (c) on the official
  test sets? Does Mondrian (binned by predicted RUL) calibration improve coverage in the decision region?
- Q2 From per-cycle coverage to engine-level risk. If replacement is triggered when the (1 - alpha) lower bound falls to
  the planning lead time (policy LB), is the fraction of engines that fail before replacement at most alpha?
  (Per-cycle coverage does not imply this, because the trigger is the first crossing of a noisy bound.)
- Q3 Engine-level risk control. Does conformal risk control (policy CRC), which calibrates the threshold on whole
  calibration engines, keep the failure fraction at or below alpha, and what does the guarantee cost compared with
  the cost-tuned policies of paper 5?
- Q4 Distribution shift. When the model and calibration come from one C-MAPSS subset and are applied to another with an
  additional fault mode (FD001 -> FD003, FD002 -> FD004) or without one (FD003 -> FD001, FD004 -> FD002), do coverage and
  risk control still hold?
No hypothesis direction is assumed.

## Data and base models (unchanged from paper 5)
NASA C-MAPSS FD001-FD004: 709 training engines run to failure; official test sets 707 engines with true RUL.
Features, target (RUL capped at 125), models and hyperparameters exactly as in paper 5:
- G: LightGBM regression (squared loss), point prediction.
- Q: LightGBM quantile regression at 0.1 (lower quantile), used for conformalized quantile regression (CQR).
Predictions: paper 5's nested scheme. Outer 5-fold grouped cross-validation by engine within each subset (seed 0);
for each outer fold, inner 5-fold out-of-fold predictions on the outer-training engines.
The inner out-of-fold predictions are the calibration set (a cross-conformal / CV+ style calibration); the held-out
outer fold is the test set. Test-set predictions use models trained on the full training set, calibrated with the
outer out-of-fold predictions of all training engines.

## Conformal lower bounds
Scores are computed on monitored calibration cycles (cycle >= 61), against the capped target y = min(RUL, 125).
- Split conformal on G: score s = yhat - y; lower bound LB = yhat - q, q = the ceil((n+1)(1-alpha))/n empirical
  quantile of s.
- CQR on Q: score s = qhat_0.1 - y; LB = qhat_0.1 - q (same quantile rule).
- Mondrian versions: scores and quantiles computed separately within bins of the base prediction
  (G: yhat; CQR: qhat) with bin edges 0, 30, 60, infinity.
Main level alpha = 0.05 (95% lower bound); also alpha = 0.10, 0.20.
Coverage = fraction of evaluation cycles with true RUL >= LB (uncapped true RUL; since LB is calibrated on the
capped target, this is conservative only above the cap). Reported over all monitored cycles, cycles with true RUL <= 50,
and per subset. Exact 95% Clopper-Pearson intervals are reported only for engine-level quantities; for cycles the
spread across the 20 outer folds is reported, because cycles within an engine are dependent.
Official test sets: coverage of LB at the last cycle of each of the 707 test engines.

## Maintenance model (unchanged from paper 5)
Decisions from cycle 61, lead time L = 10 cycles, Cp = 1, Cf = 6, cost rate per 1,000 cycles (renewal-reward).
An engine fails if there is no trigger or life <= trigger + L.

## Policies
Reference (from paper 5, recomputed with the same code): RTF, ORACLE, RUL-G and RUL-Q0.1 with cost-tuned tau.
- LB-alpha (four variants: split/CQR x global/Mondrian): trigger at the first cycle with LB <= L for 3 consecutive
  cycles. No tuning.
- CRC-alpha: trigger when the base prediction (G) <= tau for 3 consecutive cycles, with tau chosen by conformal risk
  control on the calibration engines: tau = smallest value on the grid 1..120 such that
  (n * Fhat(tau) + 1) / (n + 1) <= alpha, where Fhat(tau) is the fraction of the n calibration engines that fail under
  tau (the failure indicator is non-increasing in tau). If no grid value qualifies, tau = 120.
  CRC-Q: the same with the Q (0.1-quantile) base prediction.
alpha in {0.01, 0.02, 0.05, 0.10, 0.20}; main alpha = 0.05.

## Outcomes
Per policy: failure fraction with exact 95% Clopper-Pearson interval (engines), cost rate, mean life given up by
preventive replacements, share of the RTF-to-ORACLE gap closed. Pooled over the 709 engines and per subset.
Paired stratified bootstrap over engines (2,000 resamples, seed 0) for cost differences:
CRC-G-0.05 vs RUL-G, CRC-G-0.05 vs RUL-Q0.1, LB(best variant by protocol order: split-global) vs CRC-G at 0.05.
Trade-off curve: failure fraction and cost against alpha for LB and CRC.

Answers:
- Q1: coverage table and figure; nominal is met if the fold-median coverage >= 1 - alpha - 0.01.
- Q2: compare the LB failure fraction with alpha (and its Clopper-Pearson interval).
- Q3: CRC failure fraction vs alpha; cost difference to the cost-tuned policies (the "price of the guarantee").
- Q4: shift experiments: model trained on the full source subset; calibration = outer out-of-fold predictions of the
  source subset; evaluated on all target engines (training trajectories, run to failure). Report coverage, failure
  fraction and cost for LB-split-global and CRC-G at alpha = 0.05.

## Amendment log
(none yet)
