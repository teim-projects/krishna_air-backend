"""Reusable CRM-independent Lead Conversion Prediction Output Builder."""


def get_conversion_class(probability):
    """Classify conversion probability into High, Medium, or Low."""
    if probability >= 0.70:
        return "High"
    if probability >= 0.40:
        return "Medium"
    return "Low"


def build_conversion_output(
    feature_records,
    probabilities,
    predictions,
):
    """
    Build standardized output using Logistic Regression results.
    Probabilities are expected in the 0-to-1 range.
    """

    if len(feature_records) != len(probabilities):
        raise ValueError(
            "Number of feature records must match "
            "number of probabilities."
        )

    if len(feature_records) != len(predictions):
        raise ValueError(
            "Number of feature records must match "
            "number of predictions."
        )

    output = []

    for index, record in enumerate(feature_records):
        probability = float(probabilities[index])

        output.append({
            "lead_id": record.get("lead_id"),
            "conversion_probability": round(probability, 4),
            "conversion_prediction": int(predictions[index]),
            "conversion_class": get_conversion_class(probability),
        })

    return output
