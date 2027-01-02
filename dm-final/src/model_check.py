"""Train, cross-validation and test scores side by side, plus a picture of the decision tree.

The best model is chosen by cross-validation on train.csv. test.csv is not used to choose.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.tree import plot_tree

from baselines import MODELS, pre
from clean import NUMERIC, OUT, ROOT, SEED, TARGET


def main():
    warnings.filterwarnings("ignore")
    tr, te = pd.read_csv(OUT / "train.csv"), pd.read_csv(OUT / "test.csv")
    cv, rows, folds = StratifiedKFold(5, shuffle=True, random_state=SEED), [], {}
    for name, m in MODELS.items():
        p = make_pipeline(pre(False), m)
        s = cross_validate(p, tr, tr[TARGET], cv=cv, scoring=["accuracy", "f1_macro"])
        p.fit(tr, tr[TARGET])
        a, b = p.predict(tr), p.predict(te)
        folds[name] = s["test_f1_macro"].round(3)
        rows.append({"model": name, "train_accuracy": accuracy_score(tr[TARGET], a), "cv_accuracy": s["test_accuracy"].mean(), "test_accuracy": accuracy_score(te[TARGET], b),
                     "train_macro_f1": f1_score(tr[TARGET], a, average="macro"), "cv_macro_f1": s["test_f1_macro"].mean(), "test_macro_f1": f1_score(te[TARGET], b, average="macro")})
        if name == "decision tree":
            # Same tree on unscaled values, so the picture shows real units. Scaling does not change the order of values.
            show = ColumnTransformer([("num", SimpleImputer(strategy="median"), NUMERIC)] + pre(False).transformers[1:])
            q = make_pipeline(show, clone(m)).fit(tr, tr[TARGET])
            print("picture agrees with the scored tree on", round((q.predict(tr) == a).mean(), 3), "of training rows")
            tree, names = q[-1], [n.split("__", 1)[1] for n in q[0].get_feature_names_out()]
    T = pd.DataFrame(rows).round(3)
    T.to_csv(OUT / "train_cv_test.csv", index=False)
    print(T.to_string(index=False)); print(pd.DataFrame(folds, index=[f"fold {i}" for i in range(1, 6)]).to_string())
    print("tree depth", tree.get_depth(), "leaves", tree.get_n_leaves())
    print(pd.Series(tree.feature_importances_, names).sort_values(ascending=False).head(6).round(3).to_string())
    fig, ax = plt.subplots(figsize=(15, 7))
    plot_tree(tree, max_depth=2, feature_names=names, class_names=[c.replace("_OTHER", "").title() for c in tree.classes_], filled=True, rounded=True, impurity=False, proportion=True, label="root", fontsize=10, ax=ax)
    ax.set_title("Decision tree, first three levels", loc="left", fontweight="bold")
    fig.savefig(ROOT / "report/figures/09_decision_tree.png", dpi=170, bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
