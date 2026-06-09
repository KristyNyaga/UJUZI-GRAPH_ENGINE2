from django.contrib import admin

from .models import (
    EscoOccupation,
    EscoSkill,
    JobSeeker,
    OccupationRequirement,
    Resume,
    ResumeSkill,
    SkillHierarchy,
)


@admin.register(JobSeeker)
class JobSeekerAdmin(admin.ModelAdmin):
    list_display = ('email', 'first_name', 'last_name', 'auth_user')
    search_fields = ('email', 'first_name', 'last_name')


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = ('profile_title', 'user', 'scanned_at', 'explicit_skill_count', 'inferred_skill_count')
    list_filter = ('scanned_at',)
    search_fields = ('profile_title', 'user__email')


@admin.register(ResumeSkill)
class ResumeSkillAdmin(admin.ModelAdmin):
    list_display = ('resume', 'skill', 'acquisition_source')
    list_filter = ('acquisition_source',)


@admin.register(EscoSkill)
class EscoSkillAdmin(admin.ModelAdmin):
    list_display = ('preferred_label', 'skill_type', 'adamic_adar_weight')
    search_fields = ('preferred_label', 'skill_uri')


@admin.register(EscoOccupation)
class EscoOccupationAdmin(admin.ModelAdmin):
    list_display = ('job_title', 'sector')
    search_fields = ('job_title', 'occupation_uri')


admin.site.register(OccupationRequirement)
admin.site.register(SkillHierarchy)
