#!/usr/bin/env bash
# Reproduces every number, table and figure of the paper.
set -euo pipefail
cd "$(dirname "$0")/src"
python predict.py ../data/CMAPSSData ../results G Q0.1      # base predictions (skipped if results/preds exist; about 1 hour)
python conformal.py ../data/CMAPSSData ../results           # coverage, policies, bootstrap, test sets, shift (about 1 minute)
python figs6.py ../data/CMAPSSData ../results ../figures    # Figures 1-3
