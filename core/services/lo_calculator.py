from decimal import Decimal

from core.models import AssessmentLOMapping, Grade


def calculate_lo_achievement(enrollment, learning_outcome, *, inputs=None):
    """
    Calculate a student's achievement for one Learning Outcome.

    Returns:
        score: Provisional weighted achievement, or None.
        coverage: Percentage of configured LO weight that is graded.
        status: "provisional", "complete", or "no_data".
    """

    if inputs is None:
        mappings = AssessmentLOMapping.objects.filter(
            learning_outcome=learning_outcome, assessment__offering_id=enrollment.offering_id,
        ).select_related("assessment").order_by("pk")
    else:
        mappings = inputs.assessment_mappings[enrollment.offering_id, learning_outcome.pk]

    weighted_sum = Decimal("0")
    graded_weight = Decimal("0")
    total_weight = Decimal("0")

    for mapping in mappings:
        weight = mapping.weight
        total_weight += weight

        if inputs is None:
            score = Grade.objects.filter(
                enrollment=enrollment, assessment_id=mapping.assessment_id,
            ).values_list("score", flat=True).first()
        else:
            score = inputs.scores.get((enrollment.pk, mapping.assessment_id))

        # NULL and missing Grade records are both ungraded.
        if score is None:
            continue

        normalized_score = (
            score / mapping.assessment.max_score
        ) * Decimal("100")

        weighted_sum += normalized_score * weight
        graded_weight += weight

    if total_weight == 0:
        return {
            "score": None,
            "coverage": Decimal("0"),
            "status": "no_data",
        }

    coverage = (graded_weight / total_weight) * Decimal("100")

    if graded_weight == 0:
        return {
            "score": None,
            "coverage": coverage,
            "status": "no_data",
        }

    score = weighted_sum / graded_weight

    status = (
        "complete"
        if graded_weight == total_weight
        else "provisional"
    )

    return {
        "score": score,
        "coverage": coverage,
        "status": status,
    }