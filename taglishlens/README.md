# TaglishLens: Taglish sentiment classifier

Classifies Filipino-English (Taglish) product and service reviews as negative, neutral or positive.

**Data:** FiReCS, 10,487 reviews from Google Maps and Shopee Philippines labeled by human annotators
(7,340 train / 3,147 test). Cosme & De Leon, CC-BY-4.0. https://huggingface.co/datasets/ccosme/FiReCS
The data is not stored in this repo; download it into `data/`.

## Results (official test set, scored once)
| Model | Accuracy | Macro F1 | Latency |
|---|---|---|---|
| TF-IDF (word + char n-grams) + logistic regression | 81.4% | 0.817 | 1.4 ms/review (CPU) |
| Fine-tuned transformer | _ | _ | _ |

Hyperparameters were tuned with 5-fold cross-validation on the training set only. CV macro F1 (0.818)
matches the test score (0.817), so the baseline is not overfit to the test set.

## Error analysis (baseline)
Neutral is the hardest class (F1 0.755, against 0.818 negative and 0.877 positive). Errors are mostly
between neighbouring classes: only about 1% of negative and positive reviews are predicted as the
opposite polarity. Reading 10 random misclassified neutral reviews, most mix praise with a complaint
(for example "okey sana pero mali ang sukat"), which a bag-of-words model cannot weigh against each
other, and a few look closer to negative than neutral, which suggests some label noise. This is a
small manual sample, not a measured rate.

## Run
    pip install scikit-learn pandas mlflow joblib
    python src/baseline.py      # trains, evaluates, logs to MLflow, saves models/baseline.joblib
    mlflow ui --port 5001       # port 5000 is used by AirPlay on macOS
