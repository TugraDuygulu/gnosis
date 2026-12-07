import sqlite3

from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group
from django.db import OperationalError, transaction
from django.http import Http404, HttpResponseRedirect

from core.access import MANAGERS, role_for
from core.admin_sites import academic_admin
from core.grade_editor import GradeRevisionError, revision_token, save_admin_grade, snapshot
from core.grade_history import grade_state, record_grade_change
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
    CourseCurriculum, CourseOffering, Enrollment,
    LearningOutcome,
    AssessmentLOMapping, POFramework,
    ProgramOutcome, LOPOMapping,
])


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        try:
            return super().changeform_view(request, object_id, form_url, extra_context)
        except OperationalError as error:
            # The Admin POST's atomic block has already rolled back. Reopen via GET.
            sqlite_code = getattr(error.__cause__, "sqlite_errorcode", 0) & 0xff
            if request.method != "POST" or sqlite_code not in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                raise
            self.message_user(request, "Another save overlapped this assessment change. Nothing was saved. "
                              "Review the current values before trying again.", messages.WARNING)
            return HttpResponseRedirect(request.path)


class GradeCorrectionForm(forms.ModelForm):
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


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "assessment", "score")
    list_select_related = ("enrollment__student", "enrollment__offering__course", "assessment")

    def get_readonly_fields(self, request, obj=None):
        # A correction changes a score, not the student or assessment identity.
        return ("enrollment", "assessment") if obj else ()

    def get_form(self, request, obj=None, **kwargs):
        if obj is not None and self.has_change_permission(request, obj):
            class CorrectionForm(GradeCorrectionForm):
                editor = request.user

            kwargs["form"] = CorrectionForm
        return super().get_form(request, obj, **kwargs)

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        try:
            return super().changeform_view(request, object_id, form_url, extra_context)
        except GradeRevisionError as error:
            message = error.messages[0]
        except OperationalError as error:
            code = getattr(error.__cause__, "sqlite_errorcode", 0) & 0xff
            if request.method != "POST" or object_id is None or code not in (
                sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED,
            ):
                raise
            message = "Another grade save overlapped this correction. Nothing was saved."
        # Django's outer Admin POST transaction has rolled back. A fresh GET
        # shows the surviving value and requires a deliberate new submission.
        self.message_user(request, message + " Review the current grade below.", messages.WARNING)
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

    @transaction.atomic
    def delete_model(self, request, obj):
        grade = Grade.objects.select_for_update().get(pk=obj.pk)
        record_grade_change(request.user, grade, grade_state(grade),
                            source="Django Admin", operation="delete")
        super().delete_model(request, grade)

    @transaction.atomic
    def delete_queryset(self, request, queryset):
        for grade in queryset.select_for_update():
            record_grade_change(request.user, grade, grade_state(grade),
                                source="Django Admin", operation="delete")
        super().delete_queryset(request, queryset)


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
    CourseCurriculum, POFramework, ProgramOutcome, LearningOutcome,
    AssessmentLOMapping, LOPOMapping, CoursePOContribution,
], AcademicConfigurationAdmin)


@admin.register(Assessment, site=academic_admin)
class AcademicAssessmentAdmin(AcademicConfigurationAdmin, AssessmentAdmin):
    pass
