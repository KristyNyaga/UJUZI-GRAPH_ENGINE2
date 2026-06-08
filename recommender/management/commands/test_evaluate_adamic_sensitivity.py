from django.core.management.base import BaseCommand
from recommender.models import JobSeeker, Resume, EscoOccupation, ResumeSkill
from recommender.services import evaluate_specific_job

class Command(BaseCommand):
    help = 'Executes the Adamic/Adar Sensitivity Test for the Thesis.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Initializing Adamic/Adar Sensitivity Test..."))

        # 1. Select the Target Job using exact URI
        # Defaulting to Software Developer, but you can paste any URI here
        TARGET_JOB_URI = "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1" # Software Developer
        job = EscoOccupation.objects.filter(occupation_uri=TARGET_JOB_URI).first()
        
        if not job:
            self.stdout.write(self.style.ERROR(f"Could not find job with URI: '{TARGET_JOB_URI}'"))
            return

        # 2. Extract and Sort Essential Requirements by Adamic Weight
        SAFE_MEDIAN = 0.5581 # Your mathematically audited fallback
        essential_reqs = list(job.required_skills.filter(relation_type__icontains='essential'))
        
        if len(essential_reqs) < 4:
            self.stdout.write(self.style.ERROR("Target job must have at least 4 essential skills for a valid test."))
            return

        # Sort based on weight (using safe fallback for any nulls)
        essential_reqs.sort(key=lambda r: r.skill.adamic_adar_weight if r.skill.adamic_adar_weight is not None else SAFE_MEDIAN)

        # --- NEW: Diagnostic Print of Ranked Skills ---
        self.stdout.write(self.style.WARNING(f"\n[DIAGNOSTIC] Ranked Essential Skills for {job.job_title}:"))
        for rank, req in enumerate(essential_reqs, start=1):
            is_failsafe = req.skill.adamic_adar_weight is None
            weight_val = SAFE_MEDIAN if is_failsafe else req.skill.adamic_adar_weight
            
            # Explicitly tag missing data
            failsafe_tag = self.style.ERROR(" [ FAILSAFE APPLIED]") if is_failsafe else ""
            
            self.stdout.write(f"  {rank:02d}. {req.skill.preferred_label[:40]:<40} | Weight: {weight_val:.4f}{failsafe_tag}")
        self.stdout.write("--------------------------------------------------------\n")

        low_weight_req = essential_reqs[0]       # The most ubiquitous skill (e.g., communication)
        high_weight_req = essential_reqs[-1]     # The rarest/most specialized skill
        baseline_reqs = essential_reqs[1:-1]     # The core foundational skills

        # 3. Create Ghost Users for the Test
        user_A, _ = JobSeeker.objects.get_or_create(email="generalist@test.com", defaults={'first_name': 'Profile A', 'last_name': 'Generalist'})
        user_B, _ = JobSeeker.objects.get_or_create(email="specialist@test.com", defaults={'first_name': 'Profile B', 'last_name': 'Specialist'})
        
        resume_A, _ = Resume.objects.get_or_create(user=user_A, profile_title="Profile A")
        resume_B, _ = Resume.objects.get_or_create(user=user_B, profile_title="Profile B")

        try:
            # 4. Construct Profile A (Baseline + Low Weight Noise)
            resume_A.skills.all().delete()
            skills_A = [req.skill for req in baseline_reqs] + [low_weight_req.skill]
            ResumeSkill.objects.bulk_create([ResumeSkill(resume=resume_A, skill=s) for s in skills_A])

            # 5. Construct Profile B (Baseline + High Weight Specialization)
            resume_B.skills.all().delete()
            skills_B = [req.skill for req in baseline_reqs] + [high_weight_req.skill]
            ResumeSkill.objects.bulk_create([ResumeSkill(resume=resume_B, skill=s) for s in skills_B])

            # 6. Execute Discovery Engine (Phase 2)
            self.stdout.write(f"Running Asymmetric Jaccard Evaluation...\n")
            result_A = evaluate_specific_job(resume_A.resume_id, job.occupation_uri)
            result_B = evaluate_specific_job(resume_B.resume_id, job.occupation_uri)

            # --- THE DIAGNOSTIC FIX ---
            # Catch hidden pipeline errors that might be bypassing the math
            if "error" in result_A:
                self.stdout.write(self.style.ERROR(f"Engine Error Profile A: {result_A['error']}"))
                return
            if "error" in result_B:
                self.stdout.write(self.style.ERROR(f"Engine Error Profile B: {result_B['error']}"))
                return

            # Safely check both potential dictionary keys
            score_A = result_A.get('match_score', result_A.get('match_percentage', 0.0))
            score_B = result_B.get('match_score', result_B.get('match_percentage', 0.0))

            # If it still equals 0.0, print the raw output so we can see exactly what your engine returned
            if score_A == 0.0 and score_B == 0.0:
                self.stdout.write(self.style.WARNING(f"[DEBUG] RAW ENGINE OUTPUT A: {result_A}"))
                self.stdout.write(self.style.WARNING(f"[DEBUG] RAW ENGINE OUTPUT B: {result_B}"))

            delta = score_B - score_A

            # 7. Print Thesis Report
            lw_is_failsafe = low_weight_req.skill.adamic_adar_weight is None
            hw_is_failsafe = high_weight_req.skill.adamic_adar_weight is None
            
            lw_val = SAFE_MEDIAN if lw_is_failsafe else low_weight_req.skill.adamic_adar_weight
            hw_val = SAFE_MEDIAN if hw_is_failsafe else high_weight_req.skill.adamic_adar_weight

            lw_tag = " (Failsafe)" if lw_is_failsafe else ""
            hw_tag = " (Failsafe)" if hw_is_failsafe else ""

            self.stdout.write(self.style.SUCCESS("========================================================"))
            self.stdout.write(self.style.SUCCESS("    PHASE 2: ADAMIC/ADAR SENSITIVITY TEST RESULTS       "))
            self.stdout.write(self.style.SUCCESS("========================================================"))
            self.stdout.write(f"Target Job:          {job.job_title}")
            self.stdout.write(f"Total Requirements:  {len(essential_reqs)}")
            self.stdout.write("--------------------------------------------------------")
            self.stdout.write(f"Ubiquitous Node (Low Wt):  '{low_weight_req.skill.preferred_label}' (Weight: {lw_val:.4f}){lw_tag}")
            self.stdout.write(f"Specialized Node (High Wt): '{high_weight_req.skill.preferred_label}' (Weight: {hw_val:.4f}){hw_tag}")
            self.stdout.write("--------------------------------------------------------")
            self.stdout.write(f"Profile A Score (Baseline + Ubiquitous):   {score_A:.2f}%")
            self.stdout.write(f"Profile B Score (Baseline + Specialized):  {score_B:.2f}%")
            self.stdout.write("--------------------------------------------------------")
            self.stdout.write(self.style.WARNING(f"SENSITIVITY DELTA: +{delta:.2f}% in favor of Specialization"))
            self.stdout.write(self.style.SUCCESS("========================================================\n"))

        finally:
            # 8. Cleanup Database
            resume_A.delete()
            resume_B.delete()
            user_A.delete()
            user_B.delete()