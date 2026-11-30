"""Figures 1-4 of paper 6.  usage: python figs6.py DATA RESULTS FIGURES"""
import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.argv, ARGS = sys.argv[:1] + sys.argv[1:3], sys.argv
exec(open('conformal.py').read().split('# ---------------- main analysis')[0])
FIGD = ARGS[3]
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Liberation Serif', 'Times New Roman', 'DejaVu Serif'], 'font.size': 9,
                     'axes.spines.top': False, 'axes.spines.right': False, 'savefig.dpi': 600})
R = json.load(open(f'{RES}/conformal.json'))
COL = {'LB-split-global': '#1f5fa8', 'LB-split-mondrian': '#7fa7d9', 'LB-cqr-global': '#c0392b', 'LB-cqr-mondrian': '#e8a19a',
       'CRC-G': '#2e7d32', 'CRC-Q0.1': '#9ccc65'}
LAB = {'LB-split-global': 'LB split, global', 'LB-split-mondrian': 'LB split, Mondrian', 'LB-cqr-global': 'LB CQR, global',
       'LB-cqr-mondrian': 'LB CQR, Mondrian', 'CRC-G': 'CRC on point model', 'CRC-Q0.1': 'CRC on 0.1-quantile model'}
out = {}

# ---- Figure 1: coverage at alpha = 0.05 by true RUL
bins = [0, 10, 20, 30, 40, 50, 75, 100, 125, 400]; recs = []
for sub in SUBSETS:
    d = SUBD[sub]
    for k, fo in enumerate(folds(d.unit.unique())):
        te = d.unit.isin(fo).values; dcal = d[~te].reset_index(drop=True); dte = d[te].reset_index(drop=True)
        mc = dcal.cycle.values >= START; mt = dte.cycle.values >= START; y = np.minimum(dcal.rul.values, CAP)[mc]
        for kind, mon in VARS:
            m = BASE[kind]; f = calib(PRED[(m, sub)][f'inner{k}'][mc], y, 0.05, mon)
            lb = f(PRED[(m, sub)]['outer'][te]); r = dte.rul.values
            recs.append(pd.DataFrame(dict(v=vname(kind, mon), rul=r[mt], ok=(r >= lb)[mt])))
cv = pd.concat(recs); cv['bin'] = pd.cut(cv.rul, bins, right=False)
tab = cv.groupby(['v', 'bin'], observed=True).ok.mean().unstack(0)
out['fig1_coverage_by_rul'] = {str(i): {c: float(tab.loc[i, c]) for c in tab.columns} for i in tab.index}
fig, ax = plt.subplots(figsize=(5.2, 3.0)); x = np.arange(len(tab))
for v in ['LB-split-global', 'LB-split-mondrian', 'LB-cqr-global', 'LB-cqr-mondrian']:
    ax.plot(x, tab[v].values, marker='o', ms=3.5, color=COL[v], label=LAB[v])
ax.axhline(0.95, color='k', ls=':', lw=1); ax.axvspan(-0.4, 4.5, color='0.92', zorder=0)
ax.text(2.0, 0.715, 'decision region', ha='center', fontsize=8, color='0.35')
ax.set_xticks(x); ax.set_xticklabels([f'{int(i.left)}–{int(i.right)}' if i.right < 400 else f'≥{int(i.left)}' for i in tab.index], rotation=35)
ax.set_xlabel('True RUL (cycles)'); ax.set_ylabel('Coverage of 95% lower bound'); ax.set_ylim(0.7, 1.005); ax.legend(frameon=False, fontsize=7.5, loc='lower right')
fig.tight_layout(); fig.savefig(f'{FIGD}/Figure_1.pdf'); fig.savefig(f'{FIGD}/Figure_1.png', dpi=300); plt.close(fig)

# ---- Figure 2: engine failure fraction vs alpha; Figure 3: cost vs alpha
M = R['main']; A = ALPHAS
fig, axs = plt.subplots(1, 2, figsize=(6.8, 2.9))
for p in ['LB-split-global', 'LB-split-mondrian', 'LB-cqr-global', 'CRC-G', 'CRC-Q0.1']:
    ff = [M[f'{p}@{a:g}']['fail_frac'] for a in A]; cr = [M[f'{p}@{a:g}']['cost_rate'] for a in A]
    ls = '-' if p.startswith('CRC') else '--'
    axs[0].plot(A, ff, marker='o', ms=3.5, ls=ls, color=COL[p], label=LAB[p]); axs[1].plot(A, cr, marker='o', ms=3.5, ls=ls, color=COL[p], label=LAB[p])
axs[0].plot([0, 0.2], [0, 0.2], color='k', lw=1, ls=':', label='failure fraction = α')
for p, mk in (('RUL-G', 's'), ('RUL-Q0.1', '^')):
    axs[1].axhline(M[p]['cost_rate'], color='0.4', lw=0.8, ls='-.' if p == 'RUL-G' else ':')
    axs[1].text(0.205, M[p]['cost_rate'] + {'RUL-G': 0.22, 'RUL-Q0.1': 0.0}[p], {'RUL-G': ' cost-tuned, point', 'RUL-Q0.1': ' cost-tuned, 0.1-quantile'}[p], fontsize=7, va='center')
axs[1].axhline(M['ORACLE']['cost_rate'], color='k', lw=0.8); axs[1].text(0.205, M['ORACLE']['cost_rate'] - 0.22, ' perfect information', fontsize=7, va='center')
axs[0].set_xlabel('Target risk α'); axs[0].set_ylabel('Engines failing before replacement'); axs[0].set_ylim(0, 0.4)
axs[1].set_xlabel('Target risk α'); axs[1].set_ylabel('Cost per 1,000 cycles'); axs[1].set_ylim(4, 12)
axs[0].legend(frameon=False, fontsize=6.8, loc='upper left'); axs[0].set_title('(a) Engine-level risk', fontsize=9); axs[1].set_title('(b) Cost', fontsize=9)
fig.tight_layout(); fig.savefig(f'{FIGD}/Figure_2.pdf'); fig.savefig(f'{FIGD}/Figure_2.png', dpi=300); plt.close(fig)

# ---- Figure 3: example engine (FD004) with point prediction and the two 95% split lower bounds
sub = 'FD004'; d = SUBD[sub]; fl = folds(d.unit.unique()); per = pd.read_csv(f'{RES}/per_engine.csv')
cand = per[(per.dataset == sub) & (per.policy == 'LB-split-mondrian') & (per.alpha == 0.05) & per.failed].unit.values
glob_ok = per[(per.dataset == sub) & (per.policy == 'LB-split-global') & (per.alpha == 0.05) & ~per.failed].unit.values
u = int(sorted(set(cand) & set(glob_ok))[0]); k = [i for i, f in enumerate(fl) if u in f][0]
te = d.unit.isin(fl[k]).values; dcal = d[~te].reset_index(drop=True); dte = d[te].reset_index(drop=True)
mc = dcal.cycle.values >= START; y = np.minimum(dcal.rul.values, CAP)[mc]; p = PRED[('G', sub)]['outer'][te]
g = dte.unit.values == u; c = dte.cycle.values[g]; r = dte.rul.values[g]
fig, ax = plt.subplots(figsize=(5.2, 3.0))
ax.plot(c, np.minimum(r, CAP), color='k', lw=1.2, label='true RUL (capped at 125)')
ax.plot(c, p[g], color='0.55', lw=1, label='point prediction')
for mon, v in ((False, 'LB-split-global'), (True, 'LB-split-mondrian')):
    lb = calib(PRED[('G', sub)][f'inner{k}'][mc], y, 0.05, mon)(p)[g]; ax.plot(c, lb, color=COL[v], lw=1, label=LAB[v] + ' (95%)')
    t = trig_rul(c.astype(float), lb, L)
    if t is not None: ax.axvline(t, color=COL[v], ls=':', lw=1)
ax.axhline(L, color='k', lw=0.6, ls='--'); ax.axvline(c.max(), color='#c0392b', lw=1); ax.text(c.max(), 128, ' failure', color='#c0392b', fontsize=8)
ax.set_xlim(START, c.max() + 15); ax.set_ylim(-40, 140)
ax.set_xlabel('Cycle'); ax.set_ylabel('RUL (cycles)'); ax.legend(frameon=False, fontsize=7.5, loc='lower left')
fig.tight_layout(); fig.savefig(f'{FIGD}/Figure_3.pdf'); fig.savefig(f'{FIGD}/Figure_3.png', dpi=300); plt.close(fig)
out['fig3_engine'] = dict(dataset=sub, unit=u, life=int(c.max()))
json.dump(out, open(f'{RES}/figures.json', 'w'), indent=1)
print(out['fig3_engine']); print(tab.round(3))
