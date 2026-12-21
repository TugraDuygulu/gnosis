"""One enrollment's grade form and transactional, optimistic updates."""

import hashlib
import json
import re
from decimal import Decimal

from django import forms
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Subquery

from core.access import ADMIN, INSTRUCTOR, LEGACY, role_for
from core.models import Assessment, CourseOffering, Enrollment, Grade
from core.grade_history import grade_state, history_entries, record_grade_change


# Require a fresh form after replacing the ambiguous numeric controls.
SALT = "gnosis.enrollment-grade-editor.v2"
STALE_MESSAGE = (
    "Grades or course settings changed since you opened this page. "
    "Nothing was saved. Reload grades and review the latest values."
)


class GradeRevisionError(ValidationError):
    """The submitted edit is no longer valid for this actor and record."""


def snapshot(enrollment, *, lock=False):
    assessments = Assessment.objects.filter(
        offering_id=enrollment.offering_id
    ).order_by("pk")
    # Read the audit watermark and scores in the same SELECT. An audited edit
    # that restores a previous score must still invalidate the old form.
    last_edit = history_entries(enrollment.pk).order_by("-pk").values("pk")[:1]
    grades = Grade.objects.filter(enrollment=enrollment).annotate(
        last_edit=Subquery(last_edit),
    ).order_by("pk")
    if lock:
        assessments = assessments.select_for_update()
        grades = grades.select_for_update()
    assessments = list(assessments)
    grades = {grade.assessment_id: grade for grade in grades}
    payload = {
        "enrollment": [enrollment.pk, enrollment.student_id,
                       enrollment.offering_id, enrollment.status],
        "assessments": [(a.pk, a.name, str(a.max_score)) for a in assessments],
        "grades": [(g.pk, g.assessment_id, str(g.score), g.last_edit) for g in grades.values()],
    }
    revision = hashlib.sha256(
        json.dumps(payload, sort_keys=True).encode()
    ).hexdigest()
    return assessments, grades, revision


class GradeScoreField(forms.DecimalField):
    # Number inputs can send an unfinished "7e" as an empty string. Only an
    # explicitly empty text input should request clearing a recorded grade.
    widget = forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off"})
    default_error_messages = {"invalid": "Enter a complete number like 42.5 or 42,5."}

    def to_python(self, value):
        if isinstance(value, str) and value:
            # Retain the decimal comma and complete numeric forms accepted by
            # the old control. Decimal alone would also accept "7." and "1_0".
            value = value.strip().replace(",", ".")
            if not re.fullmatch(r"[+-]?(?:[0-9]*\.)?[0-9]+(?:[eE][+-]?[0-9]+)?", value):
                raise ValidationError(self.error_messages["invalid"], code="invalid")
        return super().to_python(value)


class EnrollmentGradeForm(forms.Form):
    revision = forms.CharField(widget=forms.HiddenInput)

    def __init__(self, assessments, grades, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for assessment in assessments:
            grade = grades.get(assessment.pk)
            field = GradeScoreField(
                label=assessment.name,
                required=False,
                min_value=Decimal("0"),
                max_value=assessment.max_score,
                max_digits=7,
                decimal_places=2,
                initial=grade.score if grade else None,
                help_text=f"Out of {assessment.max_score}. Leave blank if ungraded.",
            )
            field.widget.attrs.update({
                "placeholder": "Not graded",
                "data-max": str(assessment.max_score),
                # Entries shown again after a failed save still count as unsaved.
                "data-initial": "" if grade is None or grade.score is None else str(grade.score),
            })
            self.fields[f"score_{assessment.pk}"] = field

    def clean(self):
        cleaned = super().clean()
        expected = set(self.fields)
        # A prefix lets one page hold a form per enrollment (class grade book).
        prefix = f"{self.prefix}-" if self.prefix else ""
        submitted = {
            key[len(prefix):] for key in self.data
            if key.startswith(prefix + "score_")
        }
        if submitted != expected - {"revision"} or any(
            len(self.data.getlist(self.add_prefix(key))) != 1 for key in expected
        ):
            raise ValidationError(
                "The submitted form is incomplete or contains unexpected grades. "
                "Nothing was saved. Reload grades and try again."
            )
        return cleaned


def _revision_payload(enrollment, user, revision, grade_id):
    payload = [enrollment.pk, user.pk, revision]
    if grade_id is not None:
        payload.append(grade_id)
    return payload


def revision_token(enrollment, user, revision, *, grade_id=None):
    return signing.dumps(_revision_payload(enrollment, user, revision, grade_id), salt=SALT)


def _checked_snapshot(enrollment_id, user, token, *, grade_id=None):
    # Parent locks serialize this editor on databases supporting row locks.
    # SQLite instead rejects competing snapshot writes; the view handles that.
    enrollment = Enrollment.objects.get(pk=enrollment_id)
    offering = CourseOffering.objects.select_for_update().get(pk=enrollment.offering_id)
    role = role_for(user)
    if grade_id is not None and not (user.is_staff and role in (ADMIN, LEGACY)):
        raise PermissionDenied
    if role == INSTRUCTOR:
        if offering.instructor.user_id != user.pk:
            raise PermissionDenied
    elif role != ADMIN and not (role == LEGACY and user.has_perm("core.change_grade")):
        raise PermissionDenied
    enrollment = Enrollment.objects.select_for_update().get(pk=enrollment_id)
    if enrollment.offering_id != offering.pk:
        raise GradeRevisionError(STALE_MESSAGE)
    assessments, grades, revision = snapshot(enrollment, lock=True)
    try:
        expected = signing.loads(token, salt=SALT, max_age=7200)
    except signing.BadSignature as error:
        raise GradeRevisionError(
            "This editing session is invalid or expired. Nothing was saved. "
            "Reload grades before trying again."
        ) from error
    if expected != _revision_payload(enrollment, user, revision, grade_id):
        raise GradeRevisionError(STALE_MESSAGE)

    return enrollment, assessments, grades


@transaction.atomic
def save_admin_grade(grade, user, score, token):
    enrollment, assessments, grades = _checked_snapshot(
        grade.enrollment_id, user, token, grade_id=grade.pk,
    )
    current = grades.get(grade.assessment_id)
    assessment = next((a for a in assessments if a.pk == grade.assessment_id), None)
    if current is None or current.pk != grade.pk or assessment is None:
        raise GradeRevisionError(STALE_MESSAGE)
    # Recheck the model's score rules against the locked maximum before the
    # conditional update, which intentionally bypasses Model.save().
    grade.assessment = assessment
    grade.score = score
    grade.clean()
    current.assessment = assessment
    write_grade(enrollment, assessment, current, score, user, source="Django Admin")


@transaction.atomic
def save_grades(enrollment_id, user, form):
    enrollment, assessments, grades = _checked_snapshot(
        enrollment_id, user, form.cleaned_data["revision"],
    )
    for assessment in assessments:
        score = form.cleaned_data[f"score_{assessment.pk}"]
        grade = grades.get(assessment.pk)
        write_grade(enrollment, assessment, grade, score, user, source="native editor")


def write_grade(enrollment, assessment, grade, score, user, *, source):
    """Apply one validated score inside the caller's transaction and audit it."""
    if grade is None:
        if score is not None:
            grade = Grade.objects.create(
                enrollment=enrollment, assessment=assessment, score=score
            )
            record_grade_change(user, grade, None, source=source, operation="create")
    elif score != grade.score:
        before = grade_state(grade)
        # Compare-and-swap also detects an intervening Admin grade edit.
        updated = Grade.objects.filter(pk=grade.pk, score=grade.score).update(
            score=score
        )
        if updated != 1:
            raise GradeRevisionError(STALE_MESSAGE)
        grade.score = score
        record_grade_change(user, grade, before, source=source, operation="change")
