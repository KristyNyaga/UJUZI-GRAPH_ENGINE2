from django.core.management.base import BaseCommand
from recommender.models import EscoOccupation, OccupationRequirement
from django.db.models import Prefetch

class Command(BaseCommand):
    help = 'Analyzes the entire ESCO database to quantify the benefit of Transitive Closure.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Booting Topological Database Analyzer..."))
        self.stdout.write("Scanning occupational requirements and taxonomical edges. This may take a moment...\n")

        # 1. Fetch all jobs and prefetch their essential required skills and the hierarchy children
        # CORRECTED: Using OccupationRequirement and specific_children based on your models.py
        occupations = EscoOccupation.objects.prefetch_related(
            Prefetch(
                'required_skills',
                queryset=OccupationRequirement.objects.filter(relation_type__icontains='essential'),
                to_attr='essential_reqs'
            ),
            'required_skills__skill__specific_children__specific_skill'
        ).all()

        total_occupations_scanned = 0
        occupations_benefited = 0
        total_hidden_keys_unlocked = 0

        # 2. Iterate through the database
        for job in occupations:
            total_occupations_scanned += 1
            
            # The explicit requirements written in the job description
            required_skill_uris = set(req.skill.skill_uri for req in job.essential_reqs)
            
            job_hidden_keys = set()

            # For every broad requirement, look down the tree for specific children
            for req in job.essential_reqs:
                # CORRECTED: Fetching from SkillHierarchy using your exact related_name
                for edge in req.skill.specific_children.all():
                    child_uri = edge.specific_skill.skill_uri
                    
                    # If the child skill is NOT already explicitly listed in the job posting...
                    if child_uri not in required_skill_uris:
                        job_hidden_keys.add(child_uri)

            # If this job has at least one hidden key, it benefits from your algorithm
            if len(job_hidden_keys) > 0:
                occupations_benefited += 1
                total_hidden_keys_unlocked += len(job_hidden_keys)

        # 3. Calculate Thesis Metrics
        if total_occupations_scanned == 0:
            self.stdout.write(self.style.ERROR("No occupations found in the database. Did you run load_graph?"))
            return

        benefit_percentage = (occupations_benefited / total_occupations_scanned) * 100
        average_keys_per_job = total_hidden_keys_unlocked / occupations_benefited if occupations_benefited > 0 else 0

        # 4. Print the Thesis Defense Output
        self.stdout.write(self.style.SUCCESS("========================================================"))
        self.stdout.write(self.style.SUCCESS("    MACRO ANALYSIS: TRANSITIVE CLOSURE IMPACT REPORT    "))
        self.stdout.write(self.style.SUCCESS("========================================================"))
        self.stdout.write(f"Total Occupations Scanned:       {total_occupations_scanned:,}")
        self.stdout.write(f"Occupations Benefiting:          {occupations_benefited:,}")
        self.stdout.write(self.style.WARNING(f"System-Wide Impact Rate:         {benefit_percentage:.2f}%"))
        self.stdout.write("--------------------------------------------------------")
        self.stdout.write(self.style.SUCCESS(f"Total 'Hidden Keys' Unlocked:    {total_hidden_keys_unlocked:,}"))
        self.stdout.write(f"Avg. New Paths per Benefiting Job: {average_keys_per_job:.1f} skills")
        self.stdout.write("========================================================\n")