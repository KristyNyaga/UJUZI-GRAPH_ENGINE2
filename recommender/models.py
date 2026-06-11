from django.conf import settings
from django.db import models
import uuid

# Create your models here.

# ==========================================
# TRANSACTIONAL DATA (Users & Resumes)
# ==========================================

class JobSeeker(models.Model):
    user_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    auth_user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='job_seeker',
        null=True,
        blank=True,
    )
    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=150)
    last_name = models.CharField(max_length=150)

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.email})"

class Resume(models.Model):
    resume_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(JobSeeker, on_delete=models.CASCADE, related_name='resumes')
    profile_title = models.CharField(max_length=255)
    scanned_at = models.DateTimeField(null=True, blank=True)
    explicit_skill_count = models.PositiveIntegerField(default=0)
    inferred_skill_count = models.PositiveIntegerField(default=0)
    cv_snippet = models.CharField(max_length=300, blank=True, default='')
    pipeline_id = models.CharField(max_length=64, blank=True, default='')
    # Layer 4 JSON (all extracted skills, with and without URI). Display only —
    # rank_jobs, expand_user_profile, and learning paths must use ResumeSkill URIs only.
    extraction_snapshot = models.JSONField(null=True, blank=True)

    def __str__(self):
        return f"{self.profile_title} - {self.user.email}"

    @property
    def total_skill_count(self):
        return self.explicit_skill_count + self.inferred_skill_count


# ==========================================
# ONTOLOGICAL DATA (ESCO Taxonomy)
# ==========================================

#might also return alt label
class EscoSkill(models.Model):
    skill_uri = models.CharField(max_length=255, primary_key=True)
    preferred_label = models.CharField(max_length=255)
    # alt_label = models.TextField(null=True, blank=True)
    skill_type = models.CharField(max_length=100)
    
    # Null is permitted to handle isolated graph nodes (e.g., degree 0 skills)
    adamic_adar_weight = models.FloatField(null=True, blank=True) 

    def __str__(self):
        return self.preferred_label
#might return sector, description, etc. depending on what we want to show in the UI, sector isnt part of the esco data though
class EscoOccupation(models.Model):
    occupation_uri = models.CharField(max_length=255, primary_key=True)
    job_title = models.CharField(max_length=255)
    sector = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.job_title


# ==========================================
# RELATIONAL MAPPING (The Graph Edges)
# ==========================================

class ResumeSkill(models.Model):
    # record_id = models.CharField(max_length=255, primary_key=True)
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name='skills')
    skill = models.ForeignKey(EscoSkill, on_delete=models.CASCADE, related_name='resumes_with_skill')
    acquisition_source = models.CharField(max_length=255, null=True, blank=True)

    def __str__(self):
        return f"{self.resume.profile_title} -> {self.skill.preferred_label}"

class OccupationRequirement(models.Model):
    # requirement_id = models.CharField(max_length=255, primary_key=True)
    occupation = models.ForeignKey(EscoOccupation, on_delete=models.CASCADE, related_name='required_skills')
    skill = models.ForeignKey(EscoSkill, on_delete=models.CASCADE, related_name='required_by_occupations')
    relation_type = models.CharField(max_length=100, null=True, blank=True)

    def __str__(self):
        return f"{self.occupation.job_title} requires {self.skill.preferred_label}"

class SkillHierarchy(models.Model):
    # hierarchy_id = models.CharField(max_length=255, primary_key=True)
    # The specific child node (e.g., AWS EC2)
    specific_skill = models.ForeignKey(EscoSkill, on_delete=models.CASCADE, related_name='broader_parents')
    # The overarching parent node (e.g., Cloud Infrastructure)
    broader_skill = models.ForeignKey(EscoSkill, on_delete=models.CASCADE, related_name='specific_children')
    edge_type = models.CharField(max_length=100, null=True, blank=True)

    def __str__(self):
        return f"{self.specific_skill.preferred_label} -> {self.broader_skill.preferred_label}"
