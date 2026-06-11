""" from django.core.management.base import BaseCommand
from recommender.models import JobSeeker, Resume, EscoSkill
from recommender.services import process_and_save_resume, rank_jobs_and_find_gaps
from recommender.graph_builder import build_memory_graph

class Command(BaseCommand):
    help = 'Generates dummy data to test the Phase 1 Math engine.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Initializing Test Data Generation..."))

        # 1. Create a Dummy JobSeeker
        user, created = JobSeeker.objects.get_or_create(
            email="test_user@jkuat.ac.ke",
            defaults={'first_name': 'Test', 'last_name': 'Student'}
        )
        self.stdout.write(f"User '{user.email}' ready.")

        # 2. Create a Dummy Resume
        resume, created = Resume.objects.get_or_create(
            user=user,
            profile_title="Backend Developer Application 2026"
        )
        self.stdout.write(f"Resume '{resume.profile_title}' ready.")

        # 3. Simulate NLP Extraction
        react_skill = EscoSkill.objects.filter(preferred_label__icontains="flowchart").first()
        django_skill = EscoSkill.objects.filter(preferred_label__icontains="design").first()

        if not react_skill or not django_skill:
            self.stdout.write(self.style.ERROR("Could not find test skills. Ensure your graph is loaded in PostgreSQL."))
            return

        mock_nlp_array = [react_skill.skill_uri, django_skill.skill_uri]
        self.stdout.write(f"Simulating NLP Extraction: {[react_skill.preferred_label, django_skill.preferred_label]}")

        # 4. Fire the Engine! 
        self.stdout.write(self.style.WARNING("\nBooting up NetworkX Engine for CLI test..."))
        build_memory_graph() # <--- THE FIX: Manually wake up the graph
        
        self.stdout.write(self.style.WARNING("Running k=1 Transitive Closure Engine..."))
        result = process_and_save_resume(resume.resume_id, mock_nlp_array)

        # 5. Output Results
        if result.get("error"):
            self.stdout.write(self.style.ERROR(result["error"]))
            return

        self.stdout.write(self.style.SUCCESS("\n ENGINE RESULTS:"))
        self.stdout.write(f"Explicit Skills: {result['explicit_count']}")
        self.stdout.write(f"Total Expanded Skills: {result['expanded_count']}")
        self.stdout.write(f"Inferred Knowledge: {result['inferred_skills_added']} skills\n")

        self.stdout.write(self.style.SUCCESS("Database verification (Skills attached to resume):"))
        
        # 6. Query backward using your related_name='skills'
        for rs in resume.skills.all(): 
            # Visually separate inferred vs explicit in the terminal
            if rs.acquisition_source == "Explicit (NLP)":
                self.stdout.write(f"  [EXPLICIT] {rs.skill.preferred_label}")
            else:
                self.stdout.write(f"  [INFERRED] {rs.skill.preferred_label}")

# ==========================================
        # PHASE 2 TRIGGER
        # ==========================================
        self.stdout.write(self.style.WARNING("\nRunning Phase 2: Asymmetric Discovery Engine..."))
        
        # We ask the engine for the Top 3 best-fitting jobs
        top_jobs = rank_jobs_and_find_gaps(resume.resume_id, top_n=3)

        if isinstance(top_jobs, dict) and top_jobs.get("error"):
            self.stdout.write(self.style.ERROR(top_jobs["error"]))
            return

        self.stdout.write(self.style.SUCCESS("DISCOVERY COMPLETE. TOP MATCHES:"))
        
        for rank, job in enumerate(top_jobs, start=1):
            title = job['job_title']
            score = job['match_score']
            matched = job['matched_count']
            total = job['total_required']
            gap = job['missing_count']
            
            self.stdout.write(f"\n {rank}. {title} ({score}% Match)")
            self.stdout.write(f"    - Skills possessed: {matched}/{total}")
            self.stdout.write(f"    - Gap remaining: {gap} skills to learn")
            
            # Print a tiny sample of the gap payload to prove it exists
            if job['missing_skill_uris']:
                sample_gap = job['missing_skill_uris'][0]
                self.stdout.write(f"    - Gap Payload Sample URI: {sample_gap[-20:]}...") """

from django.core.management.base import BaseCommand
from recommender.models import JobSeeker, Resume, EscoSkill, EscoOccupation
from recommender.services import process_and_save_resume, evaluate_specific_job, calculate_learning_paths
from recommender.graph_builder import build_memory_graph

class Command(BaseCommand):
    help = 'Tests the entire MVP Pipeline: Phase 1 (Expansion) -> Phase 2 (Match) -> Phase 3 (Dijkstra)'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Initializing End-to-End Pipeline Test..."))

        # ==========================================
        # SETUP: DUMMY DATA & GRAPH ENGINE
        # ==========================================
        user, _ = JobSeeker.objects.get_or_create(
            email="test_user@jkuat.ac.ke",
            defaults={'first_name': 'Test', 'last_name': 'Student'}
        )
        resume, _ = Resume.objects.get_or_create(
            user=user,
            profile_title="Software Engineering Application"
        )

        self.stdout.write(self.style.WARNING("\n[SETUP] Seeding profile with extracted Jupyter array..."))

        # Mock array extracted from: software developer
        mock_nlp_array = ['http://data.europa.eu/esco/skill/209a5498-3449-4689-8ed9-bd08cab4fd78', 'http://data.europa.eu/esco/skill/21d2f96d-35f7-4e3f-9745-c533d2dd6e97', 'http://data.europa.eu/esco/skill/59ea80e1-463a-4dba-82c6-d0b6d577d532', 'http://data.europa.eu/esco/skill/6014921e-1d25-4039-adc2-04852d61880e', 'http://data.europa.eu/esco/skill/7111b95d-0ce3-441a-9d92-4c75d05c4388']

        self.stdout.write(self.style.WARNING("\n[BOOTING ENGINE] Loading NetworkX into RAM..."))
        build_memory_graph() 

        # ==========================================
        # PHASE 1: TRANSITIVE CLOSURE (EXPANSION)
        # ==========================================
        self.stdout.write(self.style.WARNING("\n[PHASE 1] Running Transitive Closure..."))
        phase_1_result = process_and_save_resume(resume.resume_id, mock_nlp_array)
        self.stdout.write(self.style.SUCCESS(f"Expanded {phase_1_result['explicit_count']} explicit skills into {phase_1_result['expanded_count']} total skills."))

        # ==========================================
        # PHASE 2: MANUAL TARGET SELECTION (UX FLOW B)
        # ==========================================
        """ self.stdout.write(self.style.WARNING("\n[PHASE 2] Simulating User selecting a Target Job..."))
        
        # Manually finding a job in the database to test with
        target_job = EscoOccupation.objects.filter(job_title__icontains="database").first()
        if not target_job:
            self.stdout.write(self.style.ERROR("Could not find a target job. Check your DB."))
            return
            
        self.stdout.write(f"User selected: {target_job.job_title}")
        
        evaluation_result = evaluate_specific_job(resume.resume_id, target_job.occupation_uri)
        if "error" in evaluation_result:
            self.stdout.write(self.style.ERROR(evaluation_result["error"]))
            return

        self.stdout.write(self.style.SUCCESS(f"Match Score: {evaluation_result['match_score']}%"))
        self.stdout.write(f"Missing Skills to learn: {len(evaluation_result['missing_skill_uris'])}") """

        # ==========================================
        # PHASE 2: MANUAL TARGET SELECTION (UX FLOW B)
        # ==========================================
        self.stdout.write(self.style.WARNING("\n[PHASE 2] Simulating User selecting a Target Job..."))
        
        # Paste your specific job URI from Jupyter here:
        TARGET_JOB_URI = 'http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1'
        # Fetch the exact job using the unique occupation_uri
        target_job = EscoOccupation.objects.filter(occupation_uri=TARGET_JOB_URI).first()
        
        if not target_job:
            self.stdout.write(self.style.ERROR(f"Could not find target job with URI: {TARGET_JOB_URI}. Check your DB."))
            return
            
        self.stdout.write(self.style.SUCCESS(f"User specifically selected: {target_job.job_title}"))
        
        evaluation_result = evaluate_specific_job(resume.resume_id, target_job.occupation_uri)
        if "error" in evaluation_result:
            self.stdout.write(self.style.ERROR(evaluation_result["error"]))
            return
        
        self.stdout.write(self.style.SUCCESS(f"Match Score: {evaluation_result['match_score']}%"))
        self.stdout.write(f"Missing Skills to learn: {len(evaluation_result['missing_skill_uris'])}")

        # ==========================================
        # PHASE 3: DIJKSTRA PATHFINDING
        # ==========================================
        self.stdout.write(self.style.WARNING("\n[PHASE 3] Running Dijkstra's Algorithm on Gaps..."))
        
        known_skills = evaluation_result['user_skill_uris']
        missing_skills = evaluation_result['missing_skill_uris']
        
        # Execute the routing!
        pathways = calculate_learning_paths(known_skills, missing_skills)

        # Print the output beautifully for the terminal
        self.stdout.write(self.style.SUCCESS("\n UPSKILLING PATHWAYS GENERATED:"))
        for idx, path in enumerate(pathways, start=1):
            
            # Fetch the human-readable name of the target gap
            gap_skill = EscoSkill.objects.get(skill_uri=path['target_gap_uri'])
            
            self.stdout.write(f"\nGap {idx}: {gap_skill.preferred_label}")
            self.stdout.write(f"Status: {path['status']} (Cost: {path['total_cognitive_cost']})")
            
            # Translate the URI paths back into human-readable labels
            if path['status'] == "Path Found":
                human_path = []
                for uri in path['optimal_path_uris']:
                    skill_obj = EscoSkill.objects.filter(skill_uri=uri).first()
                    label = skill_obj.preferred_label if skill_obj else "Unknown Skill"
                    human_path.append(label)
                
                # Print the stepping stones
                path_string = " -> ".join(human_path)
                self.stdout.write(f"Route: [Start] -> {path_string}")
            else:
                self.stdout.write(f"Route: Direct Study")