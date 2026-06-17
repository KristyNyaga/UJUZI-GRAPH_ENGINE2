from django.core.management.base import BaseCommand
from recommender.models import EscoOccupation, OccupationRequirement
from django.db.models import Prefetch

class Command(BaseCommand):
    help = 'Extracts 2 pristine examples of Transitive Closure from DIFFERENT occupations.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Hunting for diverse presentation examples...\n"))

        occupations = EscoOccupation.objects.prefetch_related(
            Prefetch(
                'required_skills',
                queryset=OccupationRequirement.objects.filter(relation_type__icontains='essential'),
                to_attr='essential_reqs'
            ),
            'required_skills__skill__specific_children__specific_skill'
        ).all()

        examples_found = 0

        for job in occupations:
            if examples_found >= 2:
                break
                
            required_skill_uris = set(req.skill.skill_uri for req in job.essential_reqs)
            job_used = False # THE FIX: Flag to ensure we only use this job once

            for req in job.essential_reqs:
                if job_used:
                    break # Skip to the next job if we already found an example here
                    
                for edge in req.skill.specific_children.all():
                    child_skill = edge.specific_skill
                    
                    # Ensure the child skill is NOT explicitly asked for by the job
                    if child_skill.skill_uri not in required_skill_uris:
                        
                        self.stdout.write(self.style.SUCCESS(f"EXAMPLE {examples_found + 1}:"))
                        self.stdout.write(f"Target Job:          {job.job_title}")
                        self.stdout.write(f"Explicitly Requires: {req.skill.preferred_label} (The Parent)")
                        self.stdout.write(f"But OMITS:           {child_skill.preferred_label} (The Child)")
                        self.stdout.write(self.style.WARNING("The Logic:"))
                        self.stdout.write(f"If a user's resume says '{child_skill.preferred_label}', a keyword matcher scores them 0%.")
                        self.stdout.write(f"Our Graph Engine infers '{req.skill.preferred_label}' and scores them a match.\n")
                        self.stdout.write("-" * 60 + "\n")
                        
                        examples_found += 1
                        job_used = True # Mark this job as used
                        break # Break the edge loop