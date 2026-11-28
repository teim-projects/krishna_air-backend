"""
Reusable CRM-independent conversion target builder.
"""

TARGET_FIELD = "converted"


def build_conversion_target(outcome_records):
    if not outcome_records:
        raise ValueError("Outcome records cannot be empty.")

    targets = []

    for index, record in enumerate(outcome_records):
        if not isinstance(record, dict):
            raise ValueError(
                f"Outcome record {index} must be a dictionary."
            )

        converted = record.get(TARGET_FIELD)

        if isinstance(converted, bool):
            targets.append(int(converted))
        elif isinstance(converted, int) and converted in (0, 1):
            targets.append(converted)
        else:
            raise ValueError(
                f"Invalid conversion outcome at record {index}. "
                "Expected True, False, 1, or 0."
            )

    if len(set(targets)) < 2:
        raise ValueError(
            "Both converted and non-converted outcomes are required."
        )

    return targets
