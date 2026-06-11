from django.core.management.base import BaseCommand
from recommender.models import JobSeeker, Resume
from recommender.services import process_and_save_resume, rank_jobs_and_find_gaps
from recommender import graph_builder

class Command(BaseCommand):
    help = 'Takes an array of skill URIs, runs Phase 1 & 2, and outputs the top 5 jobs.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Initializing Job Ranking Engine..."))

        # 1. Boot the NetworkX Engine (Required for Phase 1 Transitive Closure)
        graph_builder.build_memory_graph()
        
        if graph_builder.ACTIVE_GRAPH is None:
            self.stdout.write(self.style.ERROR("Graph failed to load."))
            return

        # ==========================================
        # CONFIGURATION: YOUR RAW SKILL URIs
        # ==========================================
        # Replace these with any URIs from your golden dataset
        INPUT_SKILL_URIS = [
            "http://data.europa.eu/esco/skill/59ea80e1-463a-4dba-82c6-d0b6d577d532", # technical drawings
            "http://data.europa.eu/esco/skill/6a899482-8bcf-40ca-ae67-579a1cc467ab", # manage engineering project
            # Add more specific skills here to build a robust profile...
            'http://data.europa.eu/esco/skill/209a5498-3449-4689-8ed9-bd08cab4fd78',
            'http://data.europa.eu/esco/skill/21d2f96d-35f7-4e3f-9745-c533d2dd6e97', 
            'http://data.europa.eu/esco/skill/59ea80e1-463a-4dba-82c6-d0b6d577d532', 
            'http://data.europa.eu/esco/skill/6014921e-1d25-4039-adc2-04852d61880e', 
            'http://data.europa.eu/esco/skill/7111b95d-0ce3-441a-9d92-4c75d05c4388'
        ]

        self.stdout.write(f"\n[INPUT] Received {len(INPUT_SKILL_URIS)} explicit skill URIs.")

        # 2. Setup a Temporary Mock User for the Engine
        user, _ = JobSeeker.objects.get_or_create(email="rank_tester@test.com", defaults={'first_name': 'Rank', 'last_name': 'Tester'})
        resume, _ = Resume.objects.get_or_create(user=user, profile_title="Ranking Profile")

        try:
            # 3. Execute Phase 1: Transitive Closure (Profile Expansion)
            self.stdout.write(self.style.WARNING("Running Phase 1: Expanding Profile..."))
            
            # This calls your exact services function to infer the broader parents
            phase1_result = process_and_save_resume(resume.resume_id, INPUT_SKILL_URIS)
            
            if "error" in phase1_result:
                self.stdout.write(self.style.ERROR(f"Phase 1 Error: {phase1_result['error']}"))
                return
            
            self.stdout.write(self.style.SUCCESS(f"Phase 1 Complete: {phase1_result['inferred_skills_added']} implicit skills inferred."))

            # 4. Execute Phase 2: Adamic/Adar Job Matching
            self.stdout.write(self.style.WARNING("\nRunning Phase 2: Executing Matching Algorithms..."))
            
            # This triggers your Asymmetric Jaccard index
            top_jobs = rank_jobs_and_find_gaps(resume.resume_id, top_n=5)

            if isinstance(top_jobs, dict) and "error" in top_jobs:
                self.stdout.write(self.style.ERROR(f"Phase 2 Error: {top_jobs['error']}"))
                return

            # 5. Print the Output for your Thesis
            self.stdout.write(self.style.SUCCESS("\n========================================================"))
            self.stdout.write(self.style.SUCCESS("    PHASE 2: TOP 5 RECOMMENDED OCCUPATIONS              "))
            self.stdout.write(self.style.SUCCESS("========================================================"))
            
            if not top_jobs:
                self.stdout.write(self.style.ERROR("No matching jobs found. The user profile might be too sparse."))
            else:
                for rank, job in enumerate(top_jobs, start=1):
                    self.stdout.write(self.style.WARNING(f"{rank}. {job['job_title'].upper()}"))
                    self.stdout.write(f"   Match Score:    {job['match_score']}%")
                    self.stdout.write(f"   Skills Matched: {job['matched_count']} / {job['total_required']}")
                    self.stdout.write(f"   Knowledge Gap:  {job['missing_count']} skills missing")
                    self.stdout.write("--------------------------------------------------------")

        finally:
            # 6. Database Cleanup (The Failsafe)
            # This guarantees your test database doesn't fill up with ghost profiles
            resume.delete()
            user.delete()
            self.stdout.write(self.style.SUCCESS("\n========================================================\n"))