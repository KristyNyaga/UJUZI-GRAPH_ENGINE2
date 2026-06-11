import random
from django.core.management.base import BaseCommand
from recommender.models import JobSeeker, Resume, EscoOccupation, EscoSkill, ResumeSkill
from recommender.services import rank_jobs_and_find_gaps

class Command(BaseCommand):
    help = 'Executes the Leave-One-Out Synthetic Evaluation for Thesis Metrics.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Initializing Synthetic Evaluation Protocol..."))

        # --- TEST PARAMETERS ---
        SAMPLE_SIZE = 50           # Number of jobs to test against
        DROP_RATE = 0.30           # Simulate human error by deleting 30% of required skills
        NOISE_INJECTION = 3        # Inject 3 totally random/unrelated skills
        
        # 1. Fetch valid occupations (Must have at least 5 essential skills to be a good test)
        all_jobs = EscoOccupation.objects.prefetch_related('required_skills__skill').all()
        valid_jobs = [job for job in all_jobs if job.required_skills.filter(relation_type__icontains='essential').count() >= 5]

        if len(valid_jobs) < SAMPLE_SIZE:
            SAMPLE_SIZE = len(valid_jobs)
            self.stdout.write(self.style.WARNING(f"Only found {SAMPLE_SIZE} jobs with enough skills. Adjusting sample size."))

        test_jobs = random.sample(valid_jobs, SAMPLE_SIZE)

        # 2. Fetch a pool of random skills for Noise Injection
        all_skills = list(EscoSkill.objects.all())

        # 3. Create a Ghost User for testing
        ghost_user, _ = JobSeeker.objects.get_or_create(email="synthetic_tester@jkuat.ac.ke", defaults={'first_name': 'Synthetic', 'last_name': 'Tester'})
        ghost_resume, _ = Resume.objects.get_or_create(user=ghost_user, profile_title="Evaluation Ghost Profile")

        # --- METRICS TRACKING ---
        hits_at_1 = 0
        hits_at_5 = 0
        hits_at_10 = 0
        mrr_sum = 0.0

        self.stdout.write(self.style.WARNING(f"Running Phase 2 Evaluation on {SAMPLE_SIZE} perturbed profiles...\n"))

        try:
            for idx, job in enumerate(test_jobs, start=1):
                # A. Ground Truth: Get the perfect array of essential URIs
                perfect_skills = list(job.required_skills.filter(relation_type__icontains='essential'))
                
                # B. Perturbation 1 (Drop Rate): Remove a percentage of skills
                keep_count = max(1, int(len(perfect_skills) * (1 - DROP_RATE)))
                perturbed_skills = random.sample(perfect_skills, keep_count)
                uri_array = [req.skill for req in perturbed_skills]

                # C. Perturbation 2 (Noise Injection): Add random unrelated skills
                noise_skills = random.sample(all_skills, NOISE_INJECTION)
                uri_array.extend(noise_skills)

                # D. Load the perturbed array into the Ghost Resume
                ghost_resume.skills.all().delete() # Clear previous test
                ResumeSkill.objects.bulk_create([
                    ResumeSkill(resume=ghost_resume, skill=skill_obj) for skill_obj in uri_array
                ])

                # E. Execute the Routing Engine (Ask it for the Top 10)
                ranked_results = rank_jobs_and_find_gaps(ghost_resume.resume_id, top_n=10)

                # F. Evaluate the Output
                target_uri = job.occupation_uri
                rank_found = None

                for rank_idx, result in enumerate(ranked_results, start=1):
                    if result['job_uri'] == target_uri:
                        rank_found = rank_idx
                        break

                # G. Calculate Metrics
                if rank_found:
                    if rank_found == 1: hits_at_1 += 1
                    if rank_found <= 5: hits_at_5 += 1
                    if rank_found <= 10: hits_at_10 += 1
                    mrr_sum += (1.0 / rank_found)
                    
                    status = self.style.SUCCESS(f"Rank {rank_found}")
                else:
                    status = self.style.ERROR("Missed (Not in Top 10)")

                self.stdout.write(f"Test {idx}/{SAMPLE_SIZE} | Target: {job.job_title[:30]:<30} | Result: {status}")

        finally:
            # 4. CRITICAL CLEANUP: Destroy the ghost profile so it doesn't corrupt your DB
            self.stdout.write(self.style.WARNING("\nCleaning up Ghost Profile..."))
            ghost_resume.delete()
            ghost_user.delete()

        # --- FINAL THESIS REPORT ---
        hr1 = (hits_at_1 / SAMPLE_SIZE) * 100
        hr5 = (hits_at_5 / SAMPLE_SIZE) * 100
        hr10 = (hits_at_10 / SAMPLE_SIZE) * 100
        mrr = mrr_sum / SAMPLE_SIZE

        self.stdout.write(self.style.SUCCESS("\n================================================"))
        self.stdout.write(self.style.SUCCESS("       SYNTHETIC EVALUATION RESULTS             "))
        self.stdout.write(self.style.SUCCESS("================================================"))
        self.stdout.write(f"Sample Size:         {SAMPLE_SIZE} IT Occupations")
        self.stdout.write(f"Skill Drop Rate:     {DROP_RATE * 100}% (Simulated Missing Knowledge)")
        self.stdout.write(f"Noise Injection:     {NOISE_INJECTION} random skills (Simulated Irrelevant Knowledge)")
        self.stdout.write("------------------------------------------------")
        self.stdout.write(f"HR@1 (Perfect Hit):  {hr1:.2f}%")
        self.stdout.write(f"HR@5 (Top 5 Hit):    {hr5:.2f}%")
        self.stdout.write(f"HR@10 (Top 10 Hit):  {hr10:.2f}%")
        self.stdout.write(f"Mean Reciprocal Rank:{mrr:.4f} (1.0 is perfect)")
        self.stdout.write(self.style.SUCCESS("================================================"))