"""Paper 6: conformal lower bounds and risk-controlled replacement on C-MAPSS (see ../PROTOCOL.md).
usage: python conformal.py DATA RESULTS     (needs results/preds from predict.py, models G and Q0.1)"""
import sys, json, math, numpy as np, pandas as pd
from scipy.stats import beta as Beta
from rul_lib import read, folds, trig_rul, outcome, rate, best_tau, SUBSETS, CAP, START, fit_predict

DATA, RES = sys.argv[1], sys.argv[2]
L, Cp, Cf = 10, 1.0, 6.0
ALPHAS = [0.01, 0.02, 0.05, 0.10, 0.20]
EDGES = [0, 30, 60, np.inf]
BASE = {'split': 'G', 'cqr': 'Q0.1'}
SUBD = {s: read(DATA, 'train', s) for s in SUBSETS}
PRED = {(m, s): dict(np.load(f'{RES}/preds/{m}_{s}.npz')) for m in ('G', 'Q0.1') for s in SUBSETS}


def cp_ci(k, n, a=0.05):
    lo = 0.0 if k == 0 else Beta.ppf(a / 2, k, n - k + 1); hi = 1.0 if k == n else Beta.ppf(1 - a / 2, k + 1, n - k)
    return [float(lo), float(hi)]


def cq(scores, alpha):
    s = np.sort(scores); n = len(s); r = math.ceil((n + 1) * (1 - alpha))
    return np.inf if r > n else float(s[r - 1])


def calib(base_cal, y_cal, alpha, mondrian):
    """returns a function base_pred -> lower bound"""
    sc = base_cal - y_cal
    if not mondrian:
        q = cq(sc, alpha); return lambda b: b - q
    qs = []
    for lo, hi in zip(EDGES[:-1], EDGES[1:]):
        m = (base_cal >= lo) & (base_cal < hi); qs.append(cq(sc[m], alpha) if m.sum() else cq(sc, alpha))
    def f(b):
        out = np.empty_like(b, dtype=float)
        for (lo, hi), q in zip(zip(EDGES[:-1], EDGES[1:]), qs):
            m = (b >= lo) & (b < hi); out[m] = b[m] - q
        return out
    return f


def engines(d, p):
    return [(u, d.cycle.values[ix].astype(float), p[ix], float(d.cycle.values[ix].max()))
            for u, ix in d.groupby('unit', sort=False).indices.items()]


def crc_tau(engs, alpha, grid=range(1, 121)):
    n = len(engs)
    for tau in grid:
        F = np.mean([outcome(life, trig_rul(c, p, tau), L, Cp, Cf)[2] for _, c, p, life in engs])
        if (n * F + 1) / (n + 1) <= alpha: return tau
    return grid[-1]


VARS = [('split', False), ('split', True), ('cqr', False), ('cqr', True)]
def vname(kind, mon): return f'LB-{kind}-{"mondrian" if mon else "global"}'


def evaluate(dcal, pcal, dtest, ptest, tag):
    """dcal/pcal: calibration rows and base predictions {model: array}; dtest/ptest: evaluation rows.
    Returns per-engine policy rows and per-cycle coverage records."""
    rows, cov = [], []
    mc = (dcal.cycle.values >= START); ycal = np.minimum(dcal.rul.values, CAP)[mc]
    mt = (dtest.cycle.values >= START); rul_t = dtest.rul.values
    lives = dtest.groupby('unit').cycle.max().astype(float)
    trig = {u: {} for u in lives.index}
    # reference policies (cost-tuned tau, paper 5)
    for m in ('G', 'Q0.1'):
        tau = best_tau(engines(dcal, pcal[m]), L, Cp, Cf)
        for u, c, p, _ in engines(dtest, ptest[m]): trig[u][('RUL-' + m, None)] = trig_rul(c, p, tau)
    for u, life in lives.items():
        trig[u][('RTF', None)] = None; trig[u][('ORACLE', None)] = life - L - 1
    for a in ALPHAS:
        for kind, mon in VARS:
            m = BASE[kind]; f = calib(pcal[m][mc], ycal, a, mon); lb = f(ptest[m])
            ok = rul_t >= lb
            cov.append(dict(tag=tag, alpha=a, variant=vname(kind, mon), n_all=int(mt.sum()), cov_all=float(ok[mt].mean()),
                            n_dec=int((mt & (rul_t <= 50)).sum()), cov_dec=float(ok[mt & (rul_t <= 50)].mean())))
            for u, c, p, _ in engines(dtest, lb): trig[u][(vname(kind, mon), a)] = trig_rul(c, p, L)
        for m in ('G', 'Q0.1'):
            tau = crc_tau(engines(dcal, pcal[m]), a)
            for u, c, p, _ in engines(dtest, ptest[m]): trig[u][('CRC-' + m, a)] = trig_rul(c, p, tau)
    for u, life in lives.items():
        for (pol, a), t in trig[u].items():
            o = outcome(life, t, L, Cp, Cf)
            rows.append(dict(tag=tag, unit=int(u), policy=pol, alpha=a, life=life, cost=o[0], length=o[1], failed=o[2]))
    return rows, cov


# ---------------- main analysis: nested CV within each subset
ROWS, COV = [], []
for sub in SUBSETS:
    d = SUBD[sub]
    for k, fo in enumerate(folds(d.unit.unique())):
        te = d.unit.isin(fo).values
        dcal = d[~te].reset_index(drop=True); dte = d[te].reset_index(drop=True)
        pcal = {m: PRED[(m, sub)][f'inner{k}'] for m in ('G', 'Q0.1')}
        pte = {m: PRED[(m, sub)]['outer'][te] for m in ('G', 'Q0.1')}
        r, c = evaluate(dcal, pcal, dte, pte, f'{sub}/{k}')
        for x in r: x['dataset'] = sub
        for x in c: x['dataset'] = sub
        ROWS += r; COV += c
    print(sub, 'done', flush=True)
df = pd.DataFrame(ROWS); cov = pd.DataFrame(COV)
df.to_csv(f'{RES}/per_engine.csv', index=False); cov.to_csv(f'{RES}/coverage_folds.csv', index=False)


def summarize(g):
    r = rate(list(zip(g.cost, g.length))); k = int(g.failed.sum()); n = len(g); prev = g[~g.failed]
    return dict(cost_rate=r, failures=k, n=n, fail_frac=k / n, fail_ci=cp_ci(k, n),
                wasted_mean=float((prev.life - prev.length).mean()) if len(prev) else None)


def summary_table(df):
    out = {}
    for (pol, a), g in df.groupby(['policy', df.alpha.fillna(-1)]):
        out[f'{pol}' + ('' if a < 0 else f'@{a:g}')] = summarize(g)
    rtf, orc = out['RTF']['cost_rate'], out['ORACLE']['cost_rate']
    for v in out.values(): v['gap_closed'] = (rtf - v['cost_rate']) / (rtf - orc)
    return out


R = {'main': summary_table(df)}
R['main_by_subset'] = {s: summary_table(g) for s, g in df.groupby('dataset')}
cs = {}
for (a, v), g in cov.groupby(['alpha', 'variant']):
    cs[f'{v}@{a:g}'] = dict(cov_all_pooled=float(np.average(g.cov_all, weights=g.n_all)),
                            cov_dec_pooled=float(np.average(g.cov_dec, weights=g.n_dec)),
                            cov_all_median=float(g.cov_all.median()), cov_dec_median=float(g.cov_dec.median()),
                            cov_dec_min=float(g.cov_dec.min()), cov_dec_max=float(g.cov_dec.max()),
                            by_subset={s: float(np.average(h.cov_dec, weights=h.n_dec)) for s, h in g.groupby('dataset')})
R['coverage'] = cs

# paired stratified bootstrap
def key(pol, a): return (pol, a)
piv = {}
for (pol, a), g in df.groupby(['policy', df.alpha.fillna(-1)]):
    piv[(pol, a)] = g.sort_values(['dataset', 'unit'])
ref = piv[('RTF', -1)]; strata = [np.where(ref.dataset.values == s)[0] for s in SUBSETS]
PAIRS = [(('CRC-G', 0.05), ('RUL-G', -1)), (('CRC-G', 0.05), ('RUL-Q0.1', -1)), (('LB-split-global', 0.05), ('CRC-G', 0.05)),
         (('CRC-Q0.1', 0.05), ('CRC-G', 0.05))]
rng = np.random.default_rng(0); B = {f'{a[0]}@{a[1]:g} - {b[0]}' + ('' if b[1] < 0 else f'@{b[1]:g}'): [] for a, b in PAIRS}
C = {k: v.cost.values for k, v in piv.items()}; Lg = {k: v.length.values for k, v in piv.items()}
for _ in range(2000):
    ix = np.concatenate([rng.choice(s, len(s)) for s in strata])
    for (a, b), name in zip(PAIRS, B):
        B[name].append(1000 * (C[a][ix].sum() / Lg[a][ix].sum() - C[b][ix].sum() / Lg[b][ix].sum()))
R['bootstrap'] = {}
for (a, b), name in zip(PAIRS, B):
    est = 1000 * (C[a].sum() / Lg[a].sum() - C[b].sum() / Lg[b].sum()); v = np.array(B[name])
    R['bootstrap'][name] = dict(diff=float(est), ci=[float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))])

# ---------------- official test sets: coverage at the last cycle
tst = {}
for a in ALPHAS:
    for kind, mon in VARS:
        m = BASE[kind]; hits = []; hits61 = []
        for s in SUBSETS:
            d = SUBD[s]; mc = d.cycle.values >= START
            f = calib(PRED[(m, s)]['outer'][mc], np.minimum(d.rul.values, CAP)[mc], a, mon)
            t = read(DATA, 'test', s); last = t.groupby('unit').cycle.max().values
            ok = PRED[(m, s)]['test_true'] >= f(PRED[(m, s)]['test_pred'])
            hits += ok.tolist(); hits61 += ok[last >= START].tolist()
        tst[f'{vname(kind, mon)}@{a:g}'] = dict(n=len(hits), coverage=float(np.mean(hits)), ci=cp_ci(int(np.sum(hits)), len(hits)),
                                                 n61=len(hits61), coverage61=float(np.mean(hits61)))
R['test_sets'] = tst

# ---------------- distribution shift
shift = {}
for src, tgt in [('FD001', 'FD003'), ('FD002', 'FD004'), ('FD003', 'FD001'), ('FD004', 'FD002')]:
    ds, dt = SUBD[src], SUBD[tgt]
    pcal = {m: PRED[(m, src)]['outer'] for m in ('G', 'Q0.1')}
    pt = {m: fit_predict(m, ds, dt) for m in ('G', 'Q0.1')}
    r, c = evaluate(ds, pcal, dt, pt, f'{src}->{tgt}')
    g = pd.DataFrame(r); st = summary_table(g)
    cc = {f'{x["variant"]}@{x["alpha"]:g}': dict(cov_all=x['cov_all'], cov_dec=x['cov_dec']) for x in c}
    shift[f'{src}->{tgt}'] = dict(policies=st, coverage=cc)
    print('shift', src, tgt, {k: (round(st[k]['fail_frac'], 3), round(st[k]['cost_rate'], 2)) for k in ('RUL-G', 'CRC-G@0.05', 'LB-split-global@0.05')},
          {k: round(v['cov_dec'], 3) for k, v in cc.items() if k.endswith('@0.05')}, flush=True)
R['shift'] = shift
json.dump(R, open(f'{RES}/conformal.json', 'w'), indent=1, default=float)

m = R['main']
print('MAIN', {k: (round(v['cost_rate'], 2), v['failures'], round(v['fail_frac'], 3)) for k, v in m.items() if '@0.05' in k or '@' not in k})
print('COV@0.05', {k: (round(v['cov_all_pooled'], 3), round(v['cov_dec_pooled'], 3)) for k, v in cs.items() if k.endswith('@0.05')})
print('TEST@0.05', {k: round(v['coverage'], 3) for k, v in tst.items() if k.endswith('@0.05')})
print('BOOT', {k: (round(v['diff'], 2), [round(x, 2) for x in v['ci']]) for k, v in R['bootstrap'].items()})
print('ALPHA curve', {a: {p: (m[f'{p}@{a:g}']['failures'], round(m[f'{p}@{a:g}']['cost_rate'], 2)) for p in ('LB-split-global', 'CRC-G', 'CRC-Q0.1')} for a in ALPHAS})
