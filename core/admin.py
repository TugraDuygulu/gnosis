import hashlib
import json
import sqlite3
from functools import partial

from django import forms
from django.contrib import admin, messages
from django.contrib.admin.actions import delete_selected
from django.contrib.admin.helpers import ACTION_CHECKBOX_NAME
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from django.core import signing
from django.db import OperationalError, transaction
from django.db.models import DecimalField, Max
from django.http import Http404, HttpResponseRedirect
from django.template.response import TemplateResponse
from django.urls import reverse

from core.access import MANAGERS, role_for
from core.admin_sites import academic_admin
from core.grade_editor import GradeRevisionError, GradeScoreField, revision_token, save_admin_grade, snapshot
from core.grade_history import grade_state, history_entries, record_grade_change
from .models import (
    Program, Course, Instructor, Student,
    CourseCurriculum, CourseOffering, Enrollment,
    Assessment, Grade, LearningOutcome,
    AssessmentLOMapping, POFramework,
    ProgramOutcome, LOPOMapping,
    CoursePOContribution,
)

admin.site.site_header = "Gnosis administration"
admin.site.site_title = "Gnosis admin"
admin.site.index_title = "Courses, outcomes and mappings"
admin.site.site_url = "/"
# Give the full Admin login the workspace look.
admin.site.login_template = "core/login.html"

admin.site.register([
    Program, Course,
    AssessmentLOMapping, POFramework,
    ProgramOutcome, LOPOMapping,
])


class _CommittedMessagesAdmin(admin.ModelAdmin):
    def message_user(self, request, message, level=messages.INFO, extra_tags="", fail_silently=False):
        # SQLite can still refuse COMMIT after Django queues its success notice.
        send = partial(super().message_user, request, message, level, extra_tags, fail_silently)
        if level == messages.SUCCESS:
            transaction.on_commit(send)
        else:
            send()


@admin.register(Assessment, CourseCurriculum, CourseOffering, Enrollment, LearningOutcome)
class EvidenceParentAdmin(_CommittedMessagesAdmin):
    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        try:
            return super().changeform_view(request, object_id, form_url, extra_context)
        except OperationalError as error:
            # The Admin POST's atomic block has already rolled back. Reopen via GET.
            sqlite_code = getattr(error.__cause__, "sqlite_errorcode", 0) & 0xff
            if request.method != "POST" or sqlite_code not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            self.message_user(request, f"Another save overlapped this {self.opts.verbose_name} change. "
                              "Nothing was saved. Review the current values before trying again.", messages.WARNING)
            return HttpResponseRedirect(request.path)


class GradeInputForm(forms.ModelForm):
    def clean_score(self):
        if len(self.data.getlist(self.add_prefix("score"))) != 1:
            raise forms.ValidationError("Submit one score or leave the field empty to clear it.")
        return self.cleaned_data["score"]


class GradeAddForm(GradeInputForm):
    choice_revision = forms.CharField(widget=forms.HiddenInput)
    stale = "The grade choices changed or expired. Nothing was saved."

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.signer = signing.TimestampSigner(
            key=self.editor.get_session_auth_hash(), salt="gnosis.admin.grade-add.v1", fallback_keys=[],
        )
        enrollment = self.fields["enrollment"]
        assessment = self.fields["assessment"]
        enrollment.queryset = enrollment.queryset.select_related("student", "offering__course")
        assessment.queryset = assessment.queryset.select_related("offering__course")
        assessment.label_from_instance = lambda a: f"{a} (#{a.pk}, max {a.max_score})"
        if self.is_bound:
            self._verify_choices()

    def prepare_choices(self):
        # Freeze the labels and the signed state together on every display,
        # including a failed validation. Related-object popups can rewrite
        # labels in place, so use ordinary selects for this form only.
        last_event = LogEntry.objects.aggregate(last=Max("pk"))["last"] or 0
        choices = {}
        for name in ("enrollment", "assessment"):
            field = self.fields[name]
            field.widget = forms.Select()
            options = [("", field.empty_label)]
            choices[name] = {}
            for obj in field.queryset:
                options.append((obj.pk, field.label_from_instance(obj)))
                choices[name][str(obj.pk)] = self._fingerprint(obj)
            field.choices = options
        token = self.signer.sign_object([self.editor.pk, last_event, choices], compress=True)
        if self.is_bound:
            # On an error Django redisplays the POST, ignoring initial values.
            self.data = self.data.copy()
            self.data[self.add_prefix("choice_revision")] = token
        else:
            self.initial["choice_revision"] = token

    @staticmethod
    def _fingerprint(obj):
        offering = obj.offering
        context = [obj.pk, offering.pk, offering.course_id, offering.curriculum_id,
                   offering.po_framework_id, str(offering)]
        if isinstance(obj, Enrollment):
            context.extend([obj.student_id, obj.student.student_number, obj.status])
        else:
            context.extend([obj.name, str(obj.max_score)])
        return hashlib.sha256(json.dumps(context).encode()).hexdigest()

    def _verify_choices(self):
        # Django wraps the entire Admin POST, including form construction,
        # in the same transaction as the grade and its history event.
        try:
            token, = self.data.getlist(self.add_prefix("choice_revision"))
            actor, last_event, choices = self.signer.unsign_object(token, max_age=7200)
            if actor != self.editor.pk:
                raise GradeRevisionError(self.stale)
            for name in ("enrollment", "assessment"):
                value, = self.data.getlist(self.add_prefix(name))
                if not value:
                    continue  # The required field will display its ordinary error.
                if value not in choices[name]:
                    raise GradeRevisionError(self.stale)
                obj = self.fields[name].queryset.get(pk=value)
                if choices[name][value] != self._fingerprint(obj):
                    raise GradeRevisionError(self.stale)
                # Do not let a replay recreate a grade after a later deletion.
                if name == "enrollment" and history_entries(obj.pk).filter(pk__gt=last_event).exists():
                    raise GradeRevisionError(self.stale)
        except (ValueError, signing.BadSignature, Assessment.DoesNotExist, Enrollment.DoesNotExist) as error:
            raise GradeRevisionError(self.stale) from error


class GradeCorrectionForm(GradeInputForm):
    # Missing revisions take the same recovery path as expired or invalid ones.
    revision = forms.CharField(widget=forms.HiddenInput, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            enrollment = self.instance.enrollment
            _, grades, revision = snapshot(enrollment)
            presented = grades.get(self.instance.assessment_id)
            if presented is None or presented.pk != self.instance.pk:
                raise Http404("This grade no longer exists.")
            self.initial["score"] = presented.score
            self.initial["revision"] = revision_token(
                enrollment, self.editor, revision, grade_id=presented.pk,
            )


def _deletion_signer(user):
    # Match the import confirmation convention even on a local installation
    # using the development SECRET_KEY. A password change invalidates the form.
    return signing.TimestampSigner(key=user.get_session_auth_hash(),
                                   salt="gnosis.admin.grade-delete.v1", fallback_keys=[])


def _deletion_state(user, grades, bulk):
    # One audit watermark per grade catches corrections back to the displayed
    # value. A single digest binds the exact selection without exposing scores.
    events = LogEntry.objects.filter(
        content_type=ContentType.objects.get_for_model(Grade),
        object_id__in=[str(grade.pk) for grade in grades],
    ).values("object_id").annotate(last=Max("pk"))
    latest = dict(events.values_list("object_id", "last"))
    # Include exactly the score, parent IDs, assessment name and maximum
    # that would be attributed to this deletion in the audit log.
    rows = sorted((g.pk, grade_state(g), latest.get(str(g.pk))) for g in grades)
    return [user.pk, bulk, hashlib.sha256(json.dumps(rows).encode()).hexdigest()]


@admin.register(Grade)
class GradeAdmin(_CommittedMessagesAdmin):
    formfield_overrides = {DecimalField: {"form_class": GradeScoreField}}
    delete_confirmation_template = delete_selected_confirmation_template = "admin/grade_delete.html"
    actions = ("delete_selected",)

    list_display = ("enrollment", "assessment", "score")
    list_select_related = ("enrollment__student", "enrollment__offering__course", "assessment")

    def get_readonly_fields(self, request, obj=None):
        # A correction changes a score, not the student or assessment identity.
        return ("enrollment", "assessment") if obj else ()

    def get_form(self, request, obj=None, **kwargs):
        if obj is None or self.has_change_permission(request, obj):
            class EditorForm(GradeAddForm if obj is None else GradeCorrectionForm):
                editor = request.user

            kwargs["form"] = EditorForm
        return super().get_form(request, obj, **kwargs)

    def render_change_form(self, request, context, add=False, **kwargs):
        if add:
            context["adminform"].form.prepare_choices()
        return super().render_change_form(request, context, add=add, **kwargs)

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        try:
            return super().changeform_view(request, object_id, form_url, extra_context)
        except GradeRevisionError as error:
            message = error.messages[0]
        except OperationalError as error:
            code = getattr(error.__cause__, "sqlite_errorcode", 0) & 0xff
            if request.method != "POST" or code not in (
                sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED,
            ):
                raise
            action = "entry" if object_id is None else "correction"
            message = f"Another grade save overlapped this {action}. Nothing was saved."
        # The Admin POST has rolled back. Never carry an old score into a
        # form displaying a different learner or assessment.
        retry = ("Review the learner and assessment before entering a grade again."
                 if object_id is None else "Review the current grade below.")
        self.message_user(request, f"{message} {retry}", messages.WARNING)
        return HttpResponseRedirect(request.path)

    def save_model(self, request, obj, form, change):
        if change:
            save_admin_grade(obj, request.user, form.cleaned_data["score"], form.cleaned_data["revision"])
            return
        super().save_model(request, obj, form, change)
        record_grade_change(request.user, obj, None, source="Django Admin", operation="create")

    def log_addition(self, request, obj, message):
        pass  # Structured history was saved in save_model's Admin transaction.

    def log_change(self, request, obj, message):
        pass

    def log_deletions(self, request, queryset):
        pass  # Log inside delete_model/delete_queryset, including bulk deletion.

    def delete_view(self, request, object_id, extra_context=None):
        return self._confirm_delete(request, object_id=object_id, extra_context=extra_context)

    @admin.action(permissions=["delete"], description="Delete selected grades")
    def delete_selected(self, request, queryset):
        return self._confirm_delete(request, queryset=queryset)

    def _confirm_delete(self, request, *, queryset=None, object_id=None, extra_context=None):
        # Keep Django's permission checks, collection of related objects and
        # success redirects. Sign exactly what the confirmation page shows.
        bulk = queryset is not None
        try:
            with transaction.atomic():
                if bulk:
                    selection = queryset.select_related(*self.list_select_related).select_for_update()
                    # Django skips delete_queryset if every selected row disappeared.
                    if request.POST.get("post") and not selection:
                        raise GradeRevisionError("The selection is no longer available.")
                    response = delete_selected(self, request, selection)
                else:
                    response = super().delete_view(request, object_id, extra_context)
                # A successful popup deletion also returns a TemplateResponse.
                if (isinstance(response, TemplateResponse)
                        and response.template_name == self.delete_confirmation_template):
                    context = response.context_data
                    grades = context["queryset"] if bulk else [context["object"]]
                    context["delete_revision"] = _deletion_signer(request.user).sign_object(
                        _deletion_state(request.user, grades, bulk),
                    )
                    context["confirmation_template"] = (
                        "admin/delete_selected_confirmation.html" if bulk else "admin/delete_confirmation.html"
                    )
                return response
        except GradeRevisionError:
            reason = "The deletion confirmation is stale or invalid."
        except OperationalError as error:
            code = getattr(error.__cause__, "sqlite_errorcode", 0) & 0xff
            if code not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            reason = "Another save overlapped this deletion."
        self.message_user(request, reason + " Nothing was deleted. Review the current grades.", messages.WARNING)
        return HttpResponseRedirect(reverse("admin:core_grade_changelist"))

    def _check_delete(self, request, grades, *, bulk):
        try:
            token, = request.POST.getlist("delete_revision")
            original = _deletion_signer(request.user).unsign_object(token, max_age=7200)
        except (ValueError, signing.BadSignature) as error:
            raise GradeRevisionError("Invalid confirmation.") from error
        # Django may silently filter missing IDs out of the submitted selection.
        if bulk and sorted(request.POST.getlist(ACTION_CHECKBOX_NAME)) != sorted(str(g.pk) for g in grades):
            raise GradeRevisionError("The selection changed.")
        if original != _deletion_state(request.user, grades, bulk):
            raise GradeRevisionError("The selection changed.")

    def delete_model(self, request, obj):
        grade = Grade.objects.select_related("assessment").select_for_update().get(pk=obj.pk)
        self._check_delete(request, [grade], bulk=False)
        record_grade_change(request.user, grade, grade_state(grade),
                            source="Django Admin", operation="delete")
        super().delete_model(request, grade)

    def delete_queryset(self, request, queryset):
        # The action has locked and materialized the selection. Never repeat
        # an open-ended select-across filter for the destructive statement.
        grades = list(queryset)
        self._check_delete(request, grades, bulk=True)
        for grade in grades:
            record_grade_change(request.user, grade, grade_state(grade),
                                source="Django Admin", operation="delete")
        super().delete_queryset(request, Grade.objects.filter(pk__in=[g.pk for g in grades]))


@admin.register(CoursePOContribution)
class CoursePOContributionAdmin(admin.ModelAdmin):
    list_display = ("curriculum", "program_outcome", "weight")
    list_select_related = (
        "curriculum__course",
        "program_outcome__framework",
    )


class AcademicPersonAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return () if request.user.is_superuser else ("user",)


admin.site.register([Instructor, Student], AcademicPersonAdmin)


class AdministratorOnly:
    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    has_add_permission = has_change_permission = has_delete_permission = has_view_permission


class SystemUserAdmin(AdministratorOnly, UserAdmin):
    pass


class SystemGroupAdmin(AdministratorOnly, GroupAdmin):
    pass


admin.site.unregister(get_user_model())
admin.site.unregister(Group)
admin.site.register(get_user_model(), SystemUserAdmin)
admin.site.register(Group, SystemGroupAdmin)


class AcademicConfigurationAdmin(admin.ModelAdmin):
    def has_module_permission(self, request):
        return role_for(request.user) in MANAGERS

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    has_change_permission = has_view_permission
    has_add_permission = has_module_permission

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser

    def get_readonly_fields(self, request, obj=None):
        if obj is None or request.user.is_superuser:
            return ()
        fields = [field.name for field in obj._meta.fields if field.many_to_one]
        if isinstance(obj, Assessment) and Grade.objects.filter(assessment=obj).exists():
            fields.append("max_score")
        return fields


academic_admin.register([
    POFramework, ProgramOutcome,
    AssessmentLOMapping, LOPOMapping, CoursePOContribution,
], AcademicConfigurationAdmin)


@admin.register(Assessment, CourseCurriculum, LearningOutcome, site=academic_admin)
class AcademicEvidenceParentAdmin(AcademicConfigurationAdmin, EvidenceParentAdmin):
    pass
