import re, sys
import numpy as np, pandas as pd
from scipy import sparse
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.preprocessing import normalize

df = pd.read_csv(sys.argv[1])
classes = ["BN","DE","EF","OF","RE","SA","SE","TP","UC"]

def norm(s):
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    s = re.sub(r"//[^\n]*", " ", s)
    return re.sub(r"\s+", " ", s).strip().lower()

df["norm"] = df["code"].map(norm)
print("Rows:", len(df))
print("Unique after comment/whitespace/case normalisation:", df["norm"].nunique())

hv = HashingVectorizer(analyzer="word", token_pattern=r"[A-Za-z_]\w*|\d+|[^\sA-Za-z_\d]",
                       ngram_range=(4, 4), n_features=2**22, alternate_sign=False,
                       binary=True, norm="l2")
X = hv.transform(df["norm"]).tocsr()

n = X.shape[0]
thr_list = [0.80, 0.90, 0.95, 0.99]
edges = {t: ([], []) for t in thr_list}
B = 500
for i in range(0, n, B):
    S = (X[i:i+B] @ X.T).toarray()
    for k in range(S.shape[0]):
        S[k, : i + k + 1] = 0  # upper triangle only
    for t in thr_list:
        r, c = np.nonzero(S >= t)
        edges[t][0].extend((r + i).tolist()); edges[t][1].extend(c.tolist())

lab = df[classes].values
def labset(idx): return frozenset(map(tuple, [np.nonzero(lab[j])[0] for j in idx]))

for t in thr_list:
    r, c = map(np.array, edges[t])
    A = sparse.coo_matrix((np.ones(len(r)), (r, c)), shape=(n, n))
    k, comp = connected_components(A, directed=False)
    sizes = np.bincount(comp)
    in_cluster = int((sizes[comp] > 1).sum())
    print(f"\n=== cosine >= {t} (4-gram token shingles) ===")
    print("Similar pairs:", len(r))
    print("Clusters (size>1):", int((sizes > 1).sum()), "| rows in them:", in_cluster, f"({in_cluster/n:.1%})",
          "| largest:", int(sizes.max()))
    print("Unique-ish samples if one kept per cluster:", k)
    df[f"c{int(t*100)}"] = comp
    # label mix per cluster
    mixed = 0
    for cid in np.nonzero(sizes > 1)[0]:
        idx = np.nonzero(comp == cid)[0]
        if len({tuple(lab[j]) for j in idx}) > 1: mixed += 1
    print("Clusters containing different label sets:", mixed)

# per-class rows inside multi-member clusters at 0.9
comp = df["c90"].values
sizes = np.bincount(comp)
df["c90_size"] = sizes[comp]
print("\nPer-class: rows in a >1 cluster @0.90, and #clusters (distinct) per class")
for c in classes:
    m = df[c] == 1
    print(f"  {c}: {int(m.sum()):5d} rows | {int((df.loc[m,'c90_size']>1).sum()):5d} in clusters | {df.loc[m,'c90'].nunique():5d} distinct clusters")

print("\nTop 8 largest clusters @0.90:")
for cid in np.argsort(-sizes)[:8]:
    sub = df[df["c90"] == cid]
    print(f"  size {sizes[cid]}: labels {sub['labels'].value_counts().to_dict()}")

out = sys.argv[2]
df[["id", "c80", "c90", "c95", "c99", "c90_size"]].to_csv(out, index=False)
print("\nWrote cluster ids:", out)
