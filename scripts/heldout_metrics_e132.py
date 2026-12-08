"""In-memory paired evaluation of frozen ten-class clip classifiers. No file or device I/O."""
import numpy as np


def evaluate(expected, embedding, posterior):
    """expected maps frozen source IDs to primary class IDs; each head maps IDs to raw logits."""
    ids = tuple(expected)
    if not ids or set(embedding) != set(ids) or set(posterior) != set(ids):
        raise ValueError("Incomplete or unexpected paired source IDs")
    y = np.asarray([expected[i] for i in ids])
    if y.dtype.kind not in "iu" or set(y.tolist()) != set(range(10)):
        raise ValueError("Expected integral primary IDs and all ten classes")
    result, correct = {}, {}
    for name, rows in (("embedding", embedding), ("posterior", posterior)):
        logits = np.asarray([rows[i] for i in ids], dtype=np.float64)
        if logits.shape != (len(ids), 10) or not np.isfinite(logits).all():
            raise ValueError("Expected ten finite logits per source")
        shifted = logits - logits.max(axis=1, keepdims=True)
        losses = np.logaddexp.reduce(shifted, axis=1) - shifted[np.arange(len(ids)), y]
        if not np.isfinite(losses).all():
            raise ValueError("Unrepresentable log loss")
        prediction = logits.argmax(axis=1)
        matrix = np.zeros((10, 10), dtype=int)
        np.add.at(matrix, (y, prediction), 1)
        by_true, by_pred = matrix.sum(axis=1), matrix.sum(axis=0)
        diagonal = np.diag(matrix)
        correct[name] = prediction == y
        result[name] = dict(n=len(ids), correct=int(diagonal.sum()), accuracy=float(diagonal.sum()/len(ids)),
                            macro_f1=float(np.mean(2*diagonal/(by_true+by_pred))),
                            balanced_crossentropy=float(np.mean([losses[y == c].mean() for c in range(10)])),
                            confusion_true_rows=matrix.tolist())
    a, b = correct["embedding"], correct["posterior"]
    result["paired"] = dict(both_correct=int((a & b).sum()), embedding_only=int((a & ~b).sum()),
                            posterior_only=int((~a & b).sum()), both_wrong=int((~a & ~b).sum()),
                            accuracy_difference=float((a.sum()-b.sum())/len(ids)))
    return result


def index_unique(rows):
    """Reject repeated source IDs before converting a row sequence to a mapping."""
    result = {}
    for source_id, value in rows:
        if source_id in result:
            raise ValueError("Duplicate source ID")
        result[source_id] = value
    return result
