# Risk-controlled replacement from RUL predictions: conformal prediction on NASA C-MAPSS

Code, data and results for the manuscript *"Coverage is not risk control: conformal remaining-useful-life bounds and
risk-controlled replacement decisions"* (B. S. Hora). `./run_all.sh` regenerates every number, table and figure.

The study protocol (`PROTOCOL.md`) was committed before any result was computed. The base RUL models and their
predictions are those of the companion study `rul-decision-value` (same code, `src/predict.py`).

## Contents
* `src/conformal.py`: split-conformal and CQR lower bounds (global and Mondrian), coverage, lower-bound and
  conformal-risk-control (CRC) replacement policies, cost-tuned reference policies, paired bootstrap, official test
  sets, distribution-shift experiments
* `src/figs6.py`: Figures 1-3
* `src/rul_lib.py`, `src/predict.py`: features, models and nested cross-validated predictions (from `rul-decision-value`)
* `results/conformal.json`: all reported numbers; `per_engine.csv`, `coverage_folds.csv`: per-engine and per-fold outcomes
* `results/preds/`: base predictions (LightGBM point model G and 0.1-quantile model)

## Data
NASA C-MAPSS FD001-FD004 (Saxena et al., 2008), public, in `data/CMAPSSData`.

## Run
```
pip install numpy pandas scipy scikit-learn lightgbm matplotlib
./run_all.sh
```
Tested with Python 3.13 and LightGBM 4.7.0.

## License
MIT.
