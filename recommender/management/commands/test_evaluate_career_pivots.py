from django.core.management.base import BaseCommand
from recommender.models import JobSeeker, Resume, EscoOccupation, ResumeSkill, EscoSkill
from recommender.services import evaluate_specific_job, calculate_learning_paths
from recommender import graph_builder

class Command(BaseCommand):
    help = 'Executes the Career-to-Career Pivot Evaluation for the Thesis.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Initializing Career-to-Career Pivot Evaluation..."))

        # 1. Boot the NetworkX Engine into RAM
        graph_builder.build_memory_graph()
        
        if graph_builder.ACTIVE_GRAPH is None:
            self.stdout.write(self.style.ERROR("Graph failed to load."))
            return

        # ==========================================
        # CONFIGURATION: THE ORIGIN AND TARGET URIS
        # ==========================================
        # Defaulting to Software Developer, but you can swap this with any URI from Jupyter
        ORIGIN_JOB_URI = "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1"
        
        # Define the 3 Pivot Distances (Swap URIs as needed to test different clusters)
        # Near: Database Administrator | Medium: ICT Project Manager | Far: Graphic Designer
        TARGET_PIVOTS = [
            {"label": "NEAR PIVOT", "uri": "http://data.europa.eu/esco/occupation/8c57af09-719c-42b3-be40-6ed4946236cc"},
            {"label": "MEDIUM PIVOT", "uri": "http://data.europa.eu/esco/occupation/8b6388a4-4904-471b-9331-d3b1211f5525"},
            {"label": "FAR PIVOT", "uri": "http://data.europa.eu/esco/occupation/69bcbb0a-8d80-4ecd-b0a4-9adea2a40de2"}
        ]

        # 2. Setup the Baseline User
        user, _ = JobSeeker.objects.get_or_create(email="pivot_tester@test.com", defaults={'first_name': 'Pivot', 'last_name': 'Tester'})
        resume, _ = Resume.objects.get_or_create(user=user, profile_title="Origin Profile")
        resume.skills.all().delete() # Clear previous runs

        # 3. Extract STRICTLY ESSENTIAL skills from the Origin Job
        origin_job = EscoOccupation.objects.filter(occupation_uri=ORIGIN_JOB_URI).first()
        if not origin_job:
            self.stdout.write(self.style.ERROR(f"Could not find Origin Job in DB: {ORIGIN_JOB_URI}"))
            return

        origin_essential_reqs = origin_job.required_skills.filter(relation_type__icontains='essential')
        baseline_uris = []
        
        # Anchor the mock user with these exact skills
        for req in origin_essential_reqs:
            baseline_uris.append(req.skill.skill_uri)
            ResumeSkill.objects.create(resume=resume, skill=req.skill)

        self.stdout.write(self.style.SUCCESS(f"\nOrigin Job Anchored: {origin_job.job_title.upper()}"))
        self.stdout.write(f"Anchored {len(baseline_uris)} essential skills into mock profile.")

        self.stdout.write(self.style.SUCCESS("\n========================================================"))
        self.stdout.write(self.style.SUCCESS("    PHASE 3: CAREER PIVOT FEASIBILITY & DOMAIN DISTANCE "))
        self.stdout.write(self.style.SUCCESS("========================================================"))

        # 4. Execute the Engine for each Target Pivot
        try:
            for pivot in TARGET_PIVOTS:
                target_job = EscoOccupation.objects.filter(occupation_uri=pivot["uri"]).first()
                if not target_job:
                    self.stdout.write(self.style.ERROR(f"Could not find {pivot['label']} in DB."))
                    continue

                # Run Phase 2 (Jaccard) to mathematically calculate the gap
                phase2_result = evaluate_specific_job(resume.resume_id, target_job.occupation_uri)
                if "error" in phase2_result:
                    self.stdout.write(self.style.ERROR(f"Phase 2 Error: {phase2_result['error']}"))
                    continue
                
                missing_uris = phase2_result.get('missing_skill_uris', [])
                match_score = phase2_result.get('match_percentage', 0.0)

                # Run Phase 3 (Dijkstra) to map the educational routes
                learning_paths = calculate_learning_paths(baseline_uris, missing_uris)
                
                # Analyze the Results and View Pathways
                total_gaps = len(missing_uris)
                bridged_paths = 0
                direct_study_islands = 0
                total_path_cost = 0.0

                # We will store the successful routes here to print them neatly at the end
                successful_routes_to_print = []

                for path in learning_paths:
                    if "Direct Study" in path['status']:
                        direct_study_islands += 1
                    else:
                        bridged_paths += 1
                        total_path_cost += path['total_cognitive_cost']

                        # --- THE FIX: Translating URIs to Human-Readable Names ---
                        
                        # 1. Translate the Target Gap
                        target_obj = EscoSkill.objects.filter(skill_uri=path['target_gap_uri']).first()
                        target_name = target_obj.preferred_label if target_obj else path['target_gap_uri'].split('/')[-1]
                        
                        # 2. Translate the Stepping Stones in the Route
                        readable_route = []
                        for step_uri in path['optimal_path_uris']:
                            step_obj = EscoSkill.objects.filter(skill_uri=step_uri).first()
                            step_name = step_obj.preferred_label if step_obj else step_uri.split('/')[-1]
                            readable_route.append(step_name)
                            
                        route_string = " ➔ ".join(readable_route)

                        # 3. Append to our print list
                        successful_routes_to_print.append({
                            'target': target_name,
                            'route': route_string,
                            'cost': path['total_cognitive_cost']
                        })

                        """ # --- NEW: Capture the stepping stones ---
                        # We join the array of skill names with an arrow for easy reading
                        # route_string = " ➔ ".join(path['route'])
                        successful_routes_to_print.append({
                            'target': path['target_gap_uri'], # Or however your gap name is stored
                            'route': optimal_path_uris,
                            'cost': path['total_cognitive_cost']
                        }) """

                avg_bridged_cost = (total_path_cost / bridged_paths) if bridged_paths > 0 else 0.0

                # Print Thesis Block
                self.stdout.write(self.style.WARNING(f"\n{pivot['label']} -> {target_job.job_title}"))
                self.stdout.write(f"Initial Match Score:  {match_score:.2f}%")
                self.stdout.write(f"Total Knowledge Gaps: {total_gaps} essential skills missing")
                self.stdout.write("--------------------------------------------------------")
                self.stdout.write(f"Stepping-Stone Paths Generated:  {bridged_paths} gaps bridged")
                self.stdout.write(f"Average Route Cognitive Cost:    {avg_bridged_cost:.2f}")
                self.stdout.write(f"Isolated Islands (Direct Study): {direct_study_islands} gaps forced")
                self.stdout.write("--------------------------------------------------------")
                
                # --- NEW: Print the actual routes ---
                if bridged_paths > 0:
                    self.stdout.write(self.style.SUCCESS("\n   SUCCESSFUL UPSKILLING PATHWAYS:"))
                    for route_data in successful_routes_to_print:
                        self.stdout.write(f"   Target: {route_data['target']}")
                        self.stdout.write(f"     Route:  [Start] ➔ {route_data['route']}")
                        self.stdout.write(f"     Cost:   {route_data['cost']:.2f}\n")

        finally:
            # 5. Database Cleanup
            resume.delete()
            user.delete()
            self.stdout.write(self.style.SUCCESS("\n========================================================\n"))