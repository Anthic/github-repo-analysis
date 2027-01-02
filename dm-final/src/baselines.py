"""Baselines: 5-fold stratified CV on train.csv, one final check on test.csv.

Each model runs without and with the work-rhythm columns. Every fill value,
scale and encoding is learned from training rows only.
"""
import json, warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, kruskal
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, OrdinalEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from clean import BINARY, NOMINAL, NUMERIC, ORDINAL, OUT, RHYTHM, ROOT, SEED, TARGET

SHARES = RHYTHM[:3]


def pre(with_rhythm):
    steps = [("num", make_pipeline(SimpleImputer(strategy="median"), FunctionTransformer(np.log1p), StandardScaler()), NUMERIC),
             ("nom", OneHotEncoder(handle_unknown="ignore"), NOMINAL), ("bin", "passthrough", BINARY),
             ("ord", make_pipeline(SimpleImputer(strategy="most_frequent"), OrdinalEncoder(categories=[["none", "short", "medium", "long"]])), ORDINAL)]
    if with_rhythm:
        steps += [("share", make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler()), SHARES),
                  ("block", make_pipeline(SimpleImputer(strategy="constant", fill_value="unknown"), OneHotEncoder(handle_unknown="ignore")), RHYTHM[3:])]
    return ColumnTransformer(steps)


MODELS = {"majority class": DummyClassifier(strategy="most_frequent"),
          "logistic regression": LogisticRegression(max_iter=3000, class_weight="balanced"),
          "decision tree": DecisionTreeClassifier(max_depth=6, min_samples_leaf=10, class_weight="balanced", random_state=SEED),
          "random forest": RandomForestClassifier(400, min_samples_leaf=3, class_weight="balanced", random_state=SEED, n_jobs=-1)}


def main():
    warnings.filterwarnings("ignore")
    tr, te = pd.read_csv(OUT / "train.csv"), pd.read_csv(OUT / "test.csv")
    ytr, yte = tr[TARGET], te[TARGET]
    cv, rows, best = StratifiedKFold(5, shuffle=True, random_state=SEED), [], None
    for name, m in MODELS.items():
        for wr in (False, True):
            if name == "majority class" and wr:
                continue
            p = make_pipeline(pre(wr), m)
            s = cross_validate(p, tr, ytr, cv=cv, scoring=["f1_macro", "roc_auc_ovr", "accuracy"])
            p.fit(tr, ytr)
            yh = p.predict(te)
            row = {"model": name, "rhythm": "yes" if wr else "no", "cv_macro_f1": s["test_f1_macro"].mean(), "cv_macro_f1_sd": s["test_f1_macro"].std(),
                   "cv_roc_auc": s["test_roc_auc_ovr"].mean(), "cv_accuracy": s["test_accuracy"].mean(),
                   "test_macro_f1": f1_score(yte, yh, average="macro"), "test_roc_auc": roc_auc_score(yte, p.predict_proba(te), multi_class="ovr"),
                   "test_accuracy": (yh == yte).mean()}
            rows.append(row)
            if best is None or row["cv_macro_f1"] > best[0]["cv_macro_f1"]:
                best = (row, yh)
    T = pd.DataFrame(rows).round(3)
    T.to_csv(OUT / "baseline_results.csv", index=False)
    print(T.to_string(index=False))
    labels = sorted(ytr.unique())
    print("\nbest by CV:", best[0]["model"], "| rhythm:", best[0]["rhythm"])
    print(classification_report(yte, best[1], digits=2))
    print(pd.DataFrame(confusion_matrix(yte, best[1], labels=labels), index=labels, columns=labels).to_string())
    D = pd.read_csv(OUT / "dataset.csv")
    K = D.dropna(subset=["night_commit_share"])
    print("\nwork rhythm by purpose, owners with enough commits:", len(K))
    print(K.groupby(TARGET)[SHARES].median().round(3).assign(n=K[TARGET].value_counts()).to_string())
    out = []
    for c in SHARES:
        g = [x[c].values for _, x in K.groupby(TARGET)]
        h, pv = kruskal(*g)
        out.append({"variable": c, "test": "Kruskal-Wallis", "statistic": h, "p_value": pv, "effect": (h - len(g) + 1) / (len(K) - len(g)), "effect_name": "epsilon-squared"})
    ct = pd.crosstab(K["main_time_block"], K[TARGET])
    x2, pv, _, _ = chi2_contingency(ct)
    out.append({"variable": "main_time_block", "test": "chi-square", "statistic": x2, "p_value": pv, "effect": np.sqrt(x2 / ct.values.sum() / (min(ct.shape) - 1)), "effect_name": "Cramer's V"})
    T2 = pd.DataFrame(out)
    T2.to_csv(OUT / "rhythm_tests.csv", index=False)
    print(T2.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
