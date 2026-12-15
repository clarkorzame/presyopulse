"""Baseline: TF-IDF + logistic regression for Taglish sentiment (FiReCS)."""
import time
from pathlib import Path

import joblib
import mlflow
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report,
                             confusion_matrix, precision_recall_fscore_support)
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import FeatureUnion, Pipeline

DATA = Path("data")
LABELS = ["negative", "neutral", "positive"]

train = pd.read_csv(sorted(DATA.glob("*train*.csv"))[0]).dropna(subset=["review", "label"])
test = pd.read_csv(sorted(DATA.glob("*test*.csv"))[0]).dropna(subset=["review", "label"])
print(f"train={len(train)} test={len(test)}")
print("label counts (train):", train["label"].value_counts().sort_index().to_dict())
overlap = len(set(train["review"]) & set(test["review"]))
print(f"reviews appearing in both train and test: {overlap}")

features = FeatureUnion([
    ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
    ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)),
])
pipe = Pipeline([("tfidf", features), ("clf", LogisticRegression(max_iter=2000))])

# Tune only on the training set (5-fold CV). The test set is used once, at the end.
grid = GridSearchCV(pipe, {"clf__C": [0.5, 1, 2, 4]}, cv=5, scoring="f1_macro", n_jobs=-1)
mlflow.set_experiment("taglishlens")
with mlflow.start_run(run_name="tfidf_logreg_baseline"):
    grid.fit(train["review"], train["label"])
    best = grid.best_estimator_
    pred = best.predict(test["review"])

    acc = accuracy_score(test["label"], pred)
    p, r, f1, _ = precision_recall_fscore_support(test["label"], pred, average="macro")

    texts = list(test["review"].iloc[:200])
    t0 = time.perf_counter()
    for t in texts:
        best.predict([t])
    latency_ms = (time.perf_counter() - t0) / len(texts) * 1000

    mlflow.log_params({"model": "tfidf+logreg", "best_C": grid.best_params_["clf__C"],
                       "train_rows": len(train), "test_rows": len(test)})
    mlflow.log_metrics({"cv_f1_macro": grid.best_score_, "test_accuracy": acc,
                        "test_precision_macro": p, "test_recall_macro": r,
                        "test_f1_macro": f1, "latency_ms_per_text": latency_ms})
    report = classification_report(test["label"], pred, target_names=LABELS, digits=3)
    cm = confusion_matrix(test["label"], pred)
    mlflow.log_text(report + "\n" + str(cm), "test_report.txt")

    Path("models").mkdir(exist_ok=True)
    joblib.dump(best, "models/baseline.joblib")
    mlflow.log_artifact("models/baseline.joblib")

print(report)
print("confusion matrix (rows = true, cols = predicted):\n", cm)
print(f"best C={grid.best_params_['clf__C']}  cv_f1={grid.best_score_:.4f}")
print(f"TEST accuracy={acc:.4f} precision={p:.4f} recall={r:.4f} f1={f1:.4f}")
print(f"latency={latency_ms:.2f} ms per review (single-review calls)")
