from django.conf import settings
from django.db import models, router, transaction

from django.core.exceptions import ValidationError

class Program(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=200)

    def __str__(self):
        return f"{self.code} — {self.name}"


class Course(models.Model):
    code = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=200)
    credits = models.DecimalField(
        max_digits=4,
        decimal_places=1,
    )

    def __str__(self):
        return f"{self.code} — {self.title}"


class Instructor(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="academic_instructor",
    )
    full_name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)

    def __str__(self):
        return self.full_name
class Student(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="academic_student",
    )
    program = models.ForeignKey(
        Program,
        on_delete=models.PROTECT,
        related_name="students",
    )
    student_number = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=200)

    def __str__(self):
        return f"{self.student_number} — {self.full_name}"


class _EvidenceParent(models.Model):
    """Validate moves on the form, then recheck against persisted links when saving."""

    class Meta:
        abstract = True

    def _check_move(self, using, fields, *, lock=False):
        if self.pk is None or not fields:
            return
        original = type(self).objects.using(using).filter(pk=self.pk)
        if lock:
            original = original.select_for_update()
        previous = original.values(*fields).first()
        if previous:
            changed = [field for field in fields if previous[field] != getattr(self, field + "_id")]
            if changed and self._has_dependents(using):
                raise ValidationError({field: "Cannot reassign this record while linked academic evidence "
                                              "or grade history depends on it." for field in changed})

    def clean_fields(self, exclude=None):
        super().clean_fields(exclude=exclude)
        fields = [field for field in self.guarded_fields if not exclude or field not in exclude]
        self._check_move(router.db_for_write(type(self), instance=self), fields)

    def save(self, *, using=None, update_fields=None, **kwargs):
        using = using or router.db_for_write(type(self), instance=self)
        fields = self.guarded_fields
        if update_fields is not None:
            update_fields = frozenset(update_fields)
            fields = [f for f in fields if f in update_fields or f + "_id" in update_fields]
        elif using == self._state.db:
            # Don't load deferred keys and unintentionally expand a partial update.
            fields = [f for f in fields if f + "_id" not in self.get_deferred_fields()]
        if self.pk is None or not fields:
            return super().save(using=using, update_fields=update_fields, **kwargs)
        with transaction.atomic(using=using):
            self._check_move(using, fields, lock=True)
            return super().save(using=using, update_fields=update_fields, **kwargs)


class CourseCurriculum(_EvidenceParent):
    guarded_fields = ("course",)

    def _has_dependents(self, using):
        return self.offerings.using(using).exists()

    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="curriculum_versions",
    )
    version_number = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        default="draft",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["course", "version_number"],
                name="unique_course_curriculum_version",
            )
        ]
    def __str__(self):
        return f"{self.course.code} - Curriculum v{self.version_number}"

class POFramework(models.Model):
    program = models.ForeignKey(
        Program,
        on_delete=models.PROTECT,
        related_name="po_frameworks",
    )
    version_number = models.PositiveIntegerField()
    status = models.CharField(max_length=20, default="draft")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["program", "version_number"],
                name="unique_program_po_framework_version",
            )
        ]

    def __str__(self):
        return f"{self.program.code} PO Framework v{self.version_number}"

class ProgramOutcome(models.Model):
    framework = models.ForeignKey(
        POFramework,
        on_delete=models.PROTECT,
        related_name="program_outcomes",
    )
    code = models.CharField(max_length=20)
    description = models.TextField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["framework", "code"],
                name="unique_program_outcome_code_per_framework",
            )
        ]

    def __str__(self):
        return f"{self.framework} - {self.code}"

class CourseOffering(_EvidenceParent):
    guarded_fields = ("course", "curriculum")

    def _has_dependents(self, using):
        from .grade_history import has_history

        return (AssessmentLOMapping.objects.using(using).filter(assessment__offering=self).exists()
                or Grade.objects.using(using).filter(enrollment__offering=self).exists()
                or has_history(self.enrollments.using(using).values_list("pk", flat=True), using))

    course = models.ForeignKey(
        Course,
        on_delete=models.PROTECT,
        related_name="offerings",
    )
    curriculum = models.ForeignKey(
        CourseCurriculum,
        on_delete=models.PROTECT,
        related_name="offerings",
    )
    instructor = models.ForeignKey(
        Instructor,
        on_delete=models.PROTECT,
        related_name="offerings",
    )
    po_framework = models.ForeignKey(
        "POFramework",
        on_delete=models.PROTECT,
        related_name="offerings",
        null=True,
        blank=True,
    )
    year = models.PositiveIntegerField()
    term = models.CharField(max_length=20)
    section = models.CharField(max_length=10, default="1")
    status = models.CharField(max_length=20, default="draft")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["course", "year", "term", "section"],
                name="unique_course_offering",
            )
        ]

    def clean(self):
        super().clean()

        if self.course_id and self.curriculum_id:
            if self.course_id != self.curriculum.course_id:
                raise ValidationError({
                    "curriculum": (
                        "The selected curriculum must belong "
                        "to the offering's course."
                    )
                })

    def save(self, *, using=None, **kwargs):
        using = using or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=using):
            if self.curriculum_id is not None:
                self.curriculum = CourseCurriculum.objects.using(using).select_for_update().get(pk=self.curriculum_id)
            self.full_clean()
            return super().save(using=using, **kwargs)

    def __str__(self):
        return (
            f"{self.course.code} — "
            f"{self.term} {self.year} (Section {self.section})"
        )


class Enrollment(_EvidenceParent):
    guarded_fields = ("student", "offering")

    def _has_dependents(self, using):
        from .grade_history import has_history

        return self.grades.using(using).exists() or has_history([self.pk], using)

    student = models.ForeignKey(
        Student,
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    offering = models.ForeignKey(
        CourseOffering,
        on_delete=models.PROTECT,
        related_name="enrollments",
    )
    status = models.CharField(max_length=20, default="active")

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "offering"],
                name="unique_student_enrollment",
            )
        ]

    def __str__(self):
        return f"{self.student.student_number} — {self.offering}"


class Assessment(_EvidenceParent):
    guarded_fields = ("offering",)

    def _has_dependents(self, using):
        from .grade_history import has_assessment_history

        return (self.grades.using(using).exists()
                or self.lo_mappings.using(using).exclude(
                    learning_outcome__curriculum__offerings__pk=self.offering_id,
                ).exists()
                or has_assessment_history(self.pk, using))

    offering = models.ForeignKey(
        CourseOffering,
        on_delete=models.PROTECT,
        related_name="assessments",
    )
    name = models.CharField(max_length=100)
    max_score = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )
    course_grade_weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
    )
    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(max_score__gt=0),
                name="positive_assessment_max_score",
            ),
        ]

    def _validate_maximum(self, using, *, lock=False):
        if self.pk is None or self.max_score is None:
            return
        assessment = Assessment.objects.using(using).filter(pk=self.pk)
        if lock:
            assessment = assessment.select_for_update()
        current_max = assessment.values_list("max_score", flat=True).first()
        proposed_max = self._meta.get_field("max_score").to_python(self.max_score)
        if current_max is None or current_max == proposed_max:
            return
        if Grade.objects.using(using).filter(assessment_id=self.pk, score__gt=proposed_max).exists():
            raise ValidationError({
                "max_score": "The maximum cannot be lower than an existing recorded grade."
            })

    def clean_fields(self, exclude=None):
        super().clean_fields(exclude=exclude)
        # ModelForms exclude read-only or invalid fields from field validation.
        if not exclude or "max_score" not in exclude:
            self._validate_maximum(router.db_for_write(Assessment, instance=self))

    def save(self, *, using=None, update_fields=None, **kwargs):
        if update_fields is not None:
            update_fields = frozenset(update_fields)
        if self.pk is None or (update_fields is not None and "max_score" not in update_fields):
            return super().save(using=using, update_fields=update_fields, **kwargs)
        using = using or router.db_for_write(Assessment, instance=self)
        with transaction.atomic(using=using):
            # Do not load a deferred maximum into a partial update on the same database.
            if update_fields is not None or using != self._state.db or "max_score" not in self.get_deferred_fields():
                self._validate_maximum(using, lock=True)
            return super().save(using=using, update_fields=update_fields, **kwargs)

    def __str__(self):
        return f"{self.offering} — {self.name}"


class Grade(models.Model):
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.PROTECT,
        related_name="grades",
    )
    assessment = models.ForeignKey(
        Assessment,
        on_delete=models.PROTECT,
        related_name="grades",
    )
    score = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
    )
    def clean(self):
        super().clean()

        if self.score is not None:
            if self.score < 0:
                raise ValidationError({
                    "score": "A grade cannot be negative."
                })

            if self.assessment_id and self.score > self.assessment.max_score:
                raise ValidationError({
                    "score": "A grade cannot exceed the assessment's maximum score."
                })

        if self.enrollment_id and self.assessment_id:
            if self.enrollment.offering_id != self.assessment.offering_id:
                raise ValidationError(
                    "The assessment and enrollment must belong to the same course offering."
                )

    def save(self, *, using=None, **kwargs):
        using = using or router.db_for_write(Grade, instance=self)
        with transaction.atomic(using=using):
            # A caller may hold a parent from before a reassignment or maximum change.
            if self.enrollment_id is not None:
                current = Enrollment.objects.using(using).select_for_update().get(pk=self.enrollment_id)
                if self.enrollment.student_id != current.student_id:
                    raise ValidationError("The enrollment has changed. Reload before entering grades.")
                self.enrollment = current
            if self.assessment_id is not None:
                assessments = Assessment.objects.using(using).select_for_update()
                self.assessment = assessments.get(pk=self.assessment_id)
            self.full_clean()
            return super().save(using=using, **kwargs)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "assessment"],
                name="unique_enrollment_assessment_grade",
            )
        ]

    def __str__(self):
        return f"{self.enrollment} — {self.assessment.name}: {self.score}"


class LearningOutcome(_EvidenceParent):
    guarded_fields = ("curriculum",)

    def _has_dependents(self, using):
        return self.assessment_mappings.using(using).exists()

    curriculum = models.ForeignKey(
        CourseCurriculum,
        on_delete=models.PROTECT,
        related_name="learning_outcomes",
    )
    code = models.CharField(max_length=20)
    description = models.TextField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["curriculum", "code"],
                name="unique_learning_outcome_per_curriculum",
            )
        ]

    def __str__(self):
        return f"{self.curriculum.course.code} {self.code}"
class AssessmentLOMapping(models.Model):
    assessment = models.ForeignKey(
        Assessment,
        on_delete=models.PROTECT,
        related_name="lo_mappings",
    )
    learning_outcome = models.ForeignKey(
        LearningOutcome,
        on_delete=models.PROTECT,
        related_name="assessment_mappings",
    )
    weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["assessment", "learning_outcome"],
                name="unique_assessment_lo_mapping",
            ),
            models.CheckConstraint(
                condition=models.Q(weight__gt=0),
                name="positive_assessment_lo_weight",
            ),
        ]
    def clean(self):
        super().clean()

        if self.assessment_id and self.learning_outcome_id:
            curriculum_id = self.assessment.offering.curriculum_id

            if self.learning_outcome.curriculum_id != curriculum_id:
                raise ValidationError({
                    "learning_outcome": (
                        "The learning outcome must belong to "
                        "the assessment offering's curriculum."
                    )
                })

    def save(self, *, using=None, **kwargs):
        using = using or router.db_for_write(type(self), instance=self)
        with transaction.atomic(using=using):
            if self.assessment_id is not None:
                self.assessment = Assessment.objects.using(using).select_for_update().select_related(
                    "offering",
                ).get(pk=self.assessment_id)
            if self.learning_outcome_id is not None:
                self.learning_outcome = LearningOutcome.objects.using(using).select_for_update().get(
                    pk=self.learning_outcome_id,
                )
            self.full_clean()
            return super().save(using=using, **kwargs)

    def __str__(self):
        return (
            f"{self.assessment.name} → "
            f"{self.learning_outcome.code} ({self.weight}%)"
        )
class LOPOMapping(models.Model):
    learning_outcome = models.ForeignKey(
        LearningOutcome,
        on_delete=models.PROTECT,
        related_name="po_mappings",
    )
    program_outcome = models.ForeignKey(
        ProgramOutcome,
        on_delete=models.PROTECT,
        related_name="lo_mappings",
    )
    strength = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["learning_outcome", "program_outcome"],
                name="unique_lo_po_mapping",
            ),
            models.CheckConstraint(
                condition=models.Q(strength__gte=1, strength__lte=5),
                name="lo_po_strength_between_1_and_5",
            ),
        ]

    def __str__(self):
        return (
            f"{self.learning_outcome.code} → "
            f"{self.program_outcome.code} "
            f"(strength {self.strength})"
        )

class CoursePOContribution(models.Model):
    curriculum = models.ForeignKey(
        CourseCurriculum,
        on_delete=models.PROTECT,
        related_name="po_contributions",
    )

    program_outcome = models.ForeignKey(
        ProgramOutcome,
        on_delete=models.PROTECT,
        related_name="course_contributions",
    )

    weight = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["curriculum", "program_outcome"],
                name="unique_course_po_contribution",
            ),
            models.CheckConstraint(
                condition=models.Q(weight__gte=1, weight__lte=5),
                name="course_po_weight_between_1_and_5",
            ),
        ]


class GradeImportReceipt(models.Model):
    """Consumed confirmation nonce. Contains no grades or student identifiers."""

    nonce = models.UUIDField(primary_key=True)
    confirmed_at = models.DateTimeField(auto_now_add=True)
