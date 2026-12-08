"""Request-local ORM inputs for the existing LO, course PO and student PO calculators."""

from collections import defaultdict

from core.models import AssessmentLOMapping, CoursePOContribution, Grade, LOPOMapping


class ReportInputs:
    def __init__(self, enrollments, outcomes, *, cumulative):
        self.enrollments_by_student = defaultdict(list)
        self.course_weights = defaultdict(dict)
        self.lo_mappings = defaultdict(list)
        self.assessment_mappings = defaultdict(list)
        self.scores = {}

        if not outcomes:
            return
        rows = enrollments.select_related(
            "offering__course", "offering__curriculum", "offering__po_framework",
        ).order_by("offering__course__code", "pk")
        for enrollment in rows:
            self.enrollments_by_student[enrollment.student_id].append(enrollment)
        if not self.enrollments_by_student:
            return

        # Subqueries preserve the authorized selection without building a long IN
        # parameter list for large, multi-course rosters.
        curricula = enrollments.values("offering__curriculum_id")
        if cumulative:
            weights = CoursePOContribution.objects.filter(
                curriculum_id__in=curricula, program_outcome__in=outcomes,
            )
            for po, curriculum, weight in weights.values_list("program_outcome_id", "curriculum_id", "weight"):
                self.course_weights[po][curriculum] = weight

        mappings = LOPOMapping.objects.filter(
            learning_outcome__curriculum_id__in=curricula, program_outcome__in=outcomes,
        )
        for mapping in mappings.select_related("learning_outcome").order_by("pk"):
            self.lo_mappings[mapping.learning_outcome.curriculum_id, mapping.program_outcome_id].append(mapping)

        assessments = AssessmentLOMapping.objects.filter(
            assessment__offering_id__in=enrollments.values("offering_id"),
            learning_outcome_id__in=mappings.values("learning_outcome_id"),
        )
        for mapping in assessments.select_related("assessment").order_by("pk"):
            self.assessment_mappings[mapping.assessment.offering_id, mapping.learning_outcome_id].append(mapping)
        grades = Grade.objects.filter(
            enrollment_id__in=enrollments.values("pk"),
            assessment_id__in=assessments.values("assessment_id"),
        )
        for enrollment_id, assessment_id, score in grades.values_list("enrollment_id", "assessment_id", "score"):
            self.scores[enrollment_id, assessment_id] = score
