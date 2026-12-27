"""Merge near-dup cluster ids, then build grouped (by c90), label-stratified train/val/test splits.

usage: python -I split_dataset.py <cleaned_dir>
"""
import os, sys
import numpy as np, pandas as pd

d = sys.argv[1]
CLASSES = ["BN", "DE", "EF", "OF", "RE", "SA", "SE", "TP", "UC"]
FRAC = {"train": 0.70, "val": 0.15, "test": 0.15}
NAMES = list(FRAC)

base = pd.read_csv(os.path.join(d, "dataset_multilabel.csv"))
cl = pd.read_csv(os.path.join(d, "near_dup_clusters.csv"))
assert len(base) == len(cl) and base["id"].is_unique and cl["id"].is_unique
df = base.merge(cl, on="id", how="left", validate="1:1")
assert df[["c80", "c90", "c95", "c99", "c90_size"]].notna().all().all()
df.to_csv(os.path.join(d, "dataset_multilabel_clustered.csv"), index=False)
print("Wrote dataset_multilabel_clustered.csv", df.shape)

# group-level stats: counts of each class (plus a row-count column) per c90 cluster
feat = df.groupby("c90")[CLASSES].sum()
feat["_n"] = df.groupby("c90").size()
G = feat.values.astype(float)            # groups x (classes+1)
total = G.sum(axis=0)
target = np.array([total * FRAC[s] for s in NAMES])  # 3 x (classes+1)
# weight rare classes more (inverse of class total), so DE/EF matter as much as SA
w = 1.0 / np.maximum(total, 1)


def run(seed):
    rng = np.random.default_rng(seed)
    # biggest / rarest-bearing groups first, random tie-break
    rarity = (G[:, :-1] / np.maximum(total[:-1], 1)).max(axis=1)
    # groups carrying the largest share of any class go first; random tie-break
    order = np.lexsort((rng.random(len(G)), -rarity))
    cur = np.zeros((3, G.shape[1]))
    assign = np.empty(len(G), dtype=int)
    for i in order:
        best, bs = None, None
        for s in range(3):
            new = cur[s] + G[i]
            # relative overshoot-aware squared error vs. target, weighted per class
            cost = (((new - target[s]) * w) ** 2).sum() - (((cur[s] - target[s]) * w) ** 2).sum()
            if bs is None or cost < bs:
                best, bs = s, cost
        assign[i] = best
        cur[best] += G[i]
    err = (np.abs(cur - target) * w).sum()
    return err, assign, cur


best = min((run(s) for s in range(300)), key=lambda t: t[0])
err, assign, cur = best
gmap = dict(zip(feat.index, assign))
df["split"] = df["c90"].map(gmap).map(dict(enumerate(NAMES)))

parts = {}
for s in NAMES:
    parts[s] = df[df["split"] == s].drop(columns="split").reset_index(drop=True)
    parts[s].to_csv(os.path.join(d, f"{s}.csv"), index=False)

# ---- verification ----
print("\n== c90 overlap check ==")
for a in range(3):
    for b in range(a + 1, 3):
        ov = set(parts[NAMES[a]]["c90"]) & set(parts[NAMES[b]]["c90"])
        print(f"{NAMES[a]} & {NAMES[b]}: {len(ov)} shared clusters")
        assert not ov
ids = [set(parts[s]["id"]) for s in NAMES]
assert sum(len(x) for x in ids) == len(df) == len(set().union(*ids))
codes = [set(parts[s]["code"]) for s in NAMES]
assert not (codes[0] & codes[1]) and not (codes[0] & codes[2]) and not (codes[1] & codes[2])
print("No id/code overlap either; every row in exactly one split.")

print("\n== split sizes ==")
for s in NAMES:
    print(f"{s:5s} {len(parts[s]):5d} rows ({len(parts[s])/len(df):.1%}), {parts[s]['c90'].nunique()} clusters")

print("\n== per-class positives (share of class total) ==")
tab = pd.DataFrame({s: parts[s][CLASSES].sum() for s in NAMES})
tab["total"] = tab.sum(axis=1)
out = tab.copy()
for s in NAMES:
    out[s] = tab[s].astype(str) + " (" + (tab[s] / tab["total"] * 100).round(1).astype(str) + "%)"
print(out.to_string())

print("\n== label combos per split ==")
print(pd.DataFrame({s: parts[s]["labels"].value_counts() for s in NAMES}).fillna(0).astype(int).to_string())
