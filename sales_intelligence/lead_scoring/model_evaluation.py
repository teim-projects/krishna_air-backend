from collections import Counter

import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from .ml_model import train_lead_scoring_model


def evaluate_lead_scoring_model(
    feature_records,
    outcomes,
    test_size=0.2,
    random_state=42,
):
    """
    Evaluate the shared lead-scoring model on a held-out dataset.

    This function is CRM-independent. It accepts normalized feature
    records and verified or development labels from the caller.
    """

    if not feature_records or len(feature_records) != len(outcomes):
        raise ValueError(
            "Feature records and outcomes must have equal non-zero lengths."
        )

    if len(set(outcomes)) < 2:
        raise ValueError("At least two outcome classes are required.")

    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1.")

    X = pd.DataFrame(feature_records)
    y = pd.Series(outcomes)

    class_counts = Counter(y)

    if min(class_counts.values()) < 2:
        raise ValueError(
            "Each outcome class needs at least two records for stratified evaluation."
        )

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y,
    )

    model = train_lead_scoring_model(
        X_train.to_dict(orient="records"),
        y_train.tolist(),
    )

    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)

    classes = list(model.named_steps["classifier"].classes_)

    if 1 not in classes:
        raise ValueError("Model does not contain the positive class.")

    positive_index = classes.index(1)
    positive_probabilities = probabilities[:, positive_index]

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "precision": round(
            float(precision_score(y_test, predictions, pos_label=1, zero_division=0)),
            4,
        ),
        "recall": round(
            float(recall_score(y_test, predictions, pos_label=1, zero_division=0)),
            4,
        ),
        "f1_score": round(
            float(f1_score(y_test, predictions, pos_label=1, zero_division=0)),
            4,
        ),
        "roc_auc": round(
            float(roc_auc_score(y_test, positive_probabilities)),
            4,
        ),
        "confusion_matrix": confusion_matrix(
            y_test,
            predictions,
            labels=[0, 1],
        ).tolist(),
        "classification_report": classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=["Not Converted", "Converted"],
            output_dict=True,
            zero_division=0,
        ),
        "training_records": len(X_train),
        "testing_records": len(X_test),
        "class_distribution": dict(class_counts),
    }

    return metrics
