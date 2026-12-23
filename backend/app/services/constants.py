PROFICIENCY_LABELS = {
    0: "None",
    1: "Beginner",
    2: "Intermediate",
    3: "Advanced",
}

TIER_LABELS = {
    "must_have": "Must-Have",
    "important": "Important",
    "good_to_have": "Good-to-Have",
}

TIER_WEIGHT = {
    "must_have": 1.5,
    "important": 1.0,
    "good_to_have": 0.6,
}


def proficiency_label(level: int) -> str:
    return PROFICIENCY_LABELS.get(level, "None")
