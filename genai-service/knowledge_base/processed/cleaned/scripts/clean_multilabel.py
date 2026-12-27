import os, re, sys
import pandas as pd

src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)

df = pd.read_csv(src, usecols=["filename", "code", "label", "label_encoded"])
df["label"] = df["label"].str.strip().str.rstrip("/")
df["abbr"] = df["label"].str.extract(r"\(([A-Z]{2})\)\s*$")[0]
assert df["abbr"].notna().all()

# abbr <-> encoded consistency
m = df.groupby("abbr")["label_encoded"].nunique()
assert (m == 1).all(), m
names = df.drop_duplicates("abbr").set_index("abbr")["label"].str.replace(r"^\./Dataset/", "", regex=True)
classes = sorted(names.index)  # fixed column order

g = df.groupby("code", sort=False).agg(
    labels=("abbr", lambda s: sorted(set(s))),
    filenames=("filename", lambda s: "|".join(sorted(set(s)))),
    n_source_rows=("abbr", "size"),
).reset_index()
for c in classes:
    g[c] = g["labels"].apply(lambda l: int(c in l))
g["labels"] = g["labels"].apply(lambda l: ";".join(l))
g["n_labels"] = g[classes].sum(axis=1)
g.insert(0, "id", range(len(g)))
g = g[["id", "code", "labels", "n_labels"] + classes + ["filenames", "n_source_rows"]]

out = os.path.join(outdir, "dataset_multilabel.csv")
g.to_csv(out, index=False)

print("Written:", out, "rows:", len(g))
print("\nClass map:"); [print(f"  {c}: {names[c]}") for c in classes]
print("\nPositives per class:"); print(g[classes].sum().to_string())
print("\nn_labels distribution:"); print(g["n_labels"].value_counts().sort_index().to_string())
print("\nLabel combos:"); print(g["labels"].value_counts().to_string())
print("\nUnique code:", g["code"].is_unique, "| nulls:", int(g.isna().sum().sum()))
print("Safe rows with other labels:", int(((g["SA"] == 1) & (g["n_labels"] > 1)).sum()))
print("Rows with zero labels:", int((g["n_labels"] == 0).sum()))
