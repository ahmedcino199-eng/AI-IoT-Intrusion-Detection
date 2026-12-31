"""Metrics shared by validation and, later, the final test evaluation."""
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix

from common import LABEL_TO_FAMILY, LABELS

FAMILIES = sorted(set(LABEL_TO_FAMILY.values()))
TO_FAMILY = np.array([FAMILIES.index(LABEL_TO_FAMILY[name]) for name in LABELS])


def table_and_summary(cm, names):
    tp = np.diag(cm).astype(float)
    support, predicted = cm.sum(1), cm.sum(0)
    precision = tp / np.maximum(predicted, 1)
    recall = tp / np.maximum(support, 1)
    f1 = 2 * tp / np.maximum(support + predicted, 1)
    seen = support > 0
    table = pd.DataFrame({"precision": precision, "recall": recall, "f1": f1,
                          "support": support}, index=names)
    summary = {"accuracy": float(tp.sum() / cm.sum()),
               "macro_precision": float(precision[seen].mean()),
               "macro_recall": float(recall[seen].mean()),
               "macro_f1": float(f1[seen].mean()),
               "weighted_f1": float((f1 * support).sum() / support.sum())}
    return table, summary


def evaluate(y_true, y_pred, out_dir, prefix):
    """Save per-class tables and confusion matrices for 34 labels and 8 families."""
    result = {}
    for tag, t, p, names in [("34", y_true, y_pred, LABELS),
                             ("8", TO_FAMILY[y_true], TO_FAMILY[y_pred], FAMILIES)]:
        cm = confusion_matrix(t, p, labels=range(len(names)))
        table, result[tag] = table_and_summary(cm, names)
        table.to_csv(out_dir / f"{prefix}_per_class_{tag}.csv")
        pd.DataFrame(cm, index=names, columns=names).to_csv(out_dir / f"{prefix}_confusion_{tag}.csv")
    return result
