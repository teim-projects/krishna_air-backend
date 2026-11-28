from sales_intelligence.development_data.synthetic.lead_conversion_training_data import (
    SYNTHETIC_LEAD_CONVERSION_DATA,
)

from sales_intelligence.conversion_prediction.model import train_conversion_model


def train_development_model():
    """
    Explicitly train using fabricated development records.
    Never use this function in production.
    """
    records = SYNTHETIC_LEAD_CONVERSION_DATA

    features = [
        {
            key: value
            for key, value in record.items()
            if key != "converted"
        }
        for record in records
    ]

    outcomes = [
        int(record["converted"])
        for record in records
    ]

    return train_conversion_model(features, outcomes)
