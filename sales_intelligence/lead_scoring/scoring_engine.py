from .ml_model import train_lead_scoring_model, predict_lead_scores


def get_lead_priority(score):
    """Classify an ML-generated lead score."""
    if score >= 80:
        return "High"
    if score >= 50:
        return "Medium"
    return "Low"


def train_scoring_model(training_features, outcomes):
    """Train the CRM-independent Random Forest scoring model."""
    return train_lead_scoring_model(training_features, outcomes)


def score_leads(feature_records, model):
    """Generate ML-based lead scores and priority classifications."""
    if not feature_records:
        return []

    if model is None:
        raise ValueError("A trained model is required.")

    scores = predict_lead_scores(model, feature_records)

    if len(scores) != len(feature_records):
        raise ValueError(
            "Number of scores must match number of leads."
        )

    return [
        {
            **features,
            "lead_score": score,
            "priority": get_lead_priority(score),
        }
        for features, score in zip(feature_records, scores)
    ]


def score_lead(features, model):
    return score_leads([features], model)[0]
