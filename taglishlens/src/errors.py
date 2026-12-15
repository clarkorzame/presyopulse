import joblib
import pandas as pd
from pathlib import Path

m = joblib.load("models/baseline.joblib")
t = pd.read_csv(sorted(Path("data").glob("*test*.csv"))[0]).dropna(subset=["review", "label"])
t["label"] = t["label"].astype(int)
t["pred"] = m.predict(t["review"]).astype(int)
print("rows:", len(t), "| label values:", sorted(t["label"].unique()))

names = {0: "negative", 1: "neutral", 2: "positive"}
wrong = t[(t["label"] == 1) & (t["pred"] != 1)]
print("neutral reviews predicted wrong:", len(wrong))
for _, r in wrong.sample(min(10, len(wrong)), random_state=1).iterrows():
    print(f"- true={names[r['label']]} predicted={names[r['pred']]} | {r['review'][:200]}")
