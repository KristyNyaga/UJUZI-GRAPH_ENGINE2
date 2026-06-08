import networkx as nx
from django.db import transaction
import logging
from . import graph_builder
from .models import JobSeeker, Resume, ResumeSkill, EscoOccupation, EscoSkill
import uuid

logger = logging.getLogger(__name__)

def expand_user_profile(explicit_skill_uris):
    """
    k=1 Transitive Closure (Upward Traversal Only)
    Takes a list of explicit skill URIs and returns an expanded set 
    including their immediate broader parents.
    """
    if graph_builder.ACTIVE_GRAPH is None:
        logger.error("NetworkX Graph is not initialized!")
        return set(explicit_skill_uris)

    expanded_profile = set(explicit_skill_uris)

    for skill_uri in explicit_skill_uris:
        if skill_uri in graph_builder.ACTIVE_GRAPH:
            # Look at every edge leaving this node
            for neighbor_uri in graph_builder.ACTIVE_GRAPH.successors(skill_uri):
                edge_data = graph_builder.ACTIVE_GRAPH.get_edge_data(skill_uri, neighbor_uri)

                # Only add it to the profile if the edge goes UP to a broader parent
                if edge_data and edge_data.get('direction') == 'up':
                    expanded_profile.add(neighbor_uri)

    return expanded_profile

@transaction.atomic
def process_and_save_resume(target_resume_id, explicit_skill_uris):
    """
    k=1 Transitive Closure (Upward Traversal Only)
    Runs the k=1 Transitive Closure and saves the V_{user_expanded} vector.
    """
    try:
        # 1. Locate the specific Resume using the UUID primary key
        resume = Resume.objects.get(resume_id=target_resume_id)
    except Resume.DoesNotExist:
        logger.error(f"Resume with ID {target_resume_id} not found.")
        return {"error": "Resume not found."}

    # 2. Mathematical Expansion
    # We feed the explicit skills into the function we built in the previous step
    expanded_uris = expand_user_profile(explicit_skill_uris)
    skill_objects = EscoSkill.objects.filter(skill_uri__in=expanded_uris)

    # 3. Wipe the slate clean for THIS RESUME ONLY
    ResumeSkill.objects.filter(resume=resume).delete()

    # 4. Prepare the new objects using your exact model fields
    new_resume_skills = [
        ResumeSkill(
            resume=resume,
            skill=skill_obj,
            acquisition_source="Explicit (NLP)" if skill_obj.skill_uri in explicit_skill_uris else "Inferred (Graph)"
        )
        for skill_obj in skill_objects
    ]

    # 5. Bulk Insert
    ResumeSkill.objects.bulk_create(new_resume_skills)

    return {
        "status": "success",
        "resume_id": resume.resume_id,
        "explicit_count": len(explicit_skill_uris),
        "expanded_count": len(expanded_uris),
        "inferred_skills_added": len(expanded_uris) - len(explicit_skill_uris)
    }

# Flow A (Exploratory Discovery)
def rank_jobs_and_find_gaps(target_resume_id, top_n=5):
    """
    Phase 2 Math (Discovery)
    Implements the Adamic/Adar Weighted Asymmetric Jaccard Index.
    """
    try:
        resume = Resume.objects.get(resume_id=target_resume_id)
    except Resume.DoesNotExist:
        logger.error(f"Resume with ID {target_resume_id} not found.")
        return {"error": "Resume not found."}

    # 1. Fetch V_user_expanded
    user_skills_qs = resume.skills.all()
    user_skill_uris = set(rs.skill.skill_uri for rs in user_skills_qs)

    if not user_skill_uris:
        return {"error": "User profile is empty. Run Phase 1 first."}

    all_jobs = EscoOccupation.objects.prefetch_related('required_skills__skill').all()
    ranked_jobs = []

    for job in all_jobs:
        # 2. Extract ONLY Essential Job Requirements and their Adamic Weights
        job_requirements = {}
        
        # We iterate through the RAM-cached prefetch to avoid N+1 database queries
        for req in job.required_skills.all():
            
            # THE FIX: Safely check if the relation_type contains 'essential'
            if req.relation_type and 'essential' in req.relation_type.lower():
                
                # Use the mathematically audited functional median
                SAFE_MEDIAN_WEIGHT = 0.5581
                weight = req.skill.adamic_adar_weight if req.skill.adamic_adar_weight is not None else SAFE_MEDIAN_WEIGHT
                
                job_requirements[req.skill.skill_uri] = weight

        # If a job has zero essential skills (data corruption), skip it
        if not job_requirements:
            continue 

        job_skill_uris = set(job_requirements.keys())

        # ==========================================
        # PHASE 2: WEIGHTED ADAMIC MATH EXECUTION
        # ==========================================
        
        matched_uris = job_skill_uris.intersection(user_skill_uris)
        missing_uris = job_skill_uris.difference(user_skill_uris)

        # Instead of counting nodes, we SUM the Adamic/Adar weights
        matched_weight_sum = sum(job_requirements[uri] for uri in matched_uris)
        total_required_weight_sum = sum(job_requirements.values())

        # The Adamic Weighted Match Score (Percentage)
        match_score = (matched_weight_sum / total_required_weight_sum) if total_required_weight_sum > 0 else 0

        ranked_jobs.append({
            'job_uri': job.occupation_uri,
            'job_title': job.job_title,
            'match_score': round(match_score * 100, 2), # e.g., 87.45%
            'matched_count': len(matched_uris),
            'total_required': len(job_skill_uris),
            'missing_count': len(missing_uris),
            'missing_skill_uris': list(missing_uris) 
        })

    # Sort descending by the new weighted score
    ranked_jobs.sort(key=lambda x: x['match_score'], reverse=True)

    return ranked_jobs[:top_n]
# Flow B (Manual Target Selection)
def evaluate_specific_job(target_resume_id, target_job_uri):
    """
    UX Flow B: Evaluates the user against ONE manually selected target job.
    Returns the match score, the skill gap, and the known skills for Dijkstra.
    """
    try:
        resume = Resume.objects.get(resume_id=target_resume_id)
        job = EscoOccupation.objects.prefetch_related('required_skills__skill').get(occupation_uri=target_job_uri)
    except Resume.DoesNotExist:
        return {"error": "Resume not found."}
    except EscoOccupation.DoesNotExist:
        return {"error": "Target job not found."}

    # 1. Fetch V_user_expanded
    user_skills_qs = resume.skills.all()
    user_skill_uris = set(rs.skill.skill_uri for rs in user_skills_qs)

    if not user_skill_uris:
        return {"error": "User profile is empty. Run Phase 1 first."}

    # 2. Extract ONLY Essential Job Requirements and their Adamic Weights
    job_requirements = {}
    
    for req in job.required_skills.all():
        if req.relation_type and 'essential' in req.relation_type.lower():
            
            # The Safe Median Fallback we established, Mathematically audited functional median of the ESCO graph
            SAFE_MEDIAN_WEIGHT = 0.5581 
            weight = req.skill.adamic_adar_weight if req.skill.adamic_adar_weight is not None else SAFE_MEDIAN_WEIGHT
            
            job_requirements[req.skill.skill_uri] = weight

    if not job_requirements:
        return {"error": "Target job has no essential requirements (Data anomaly)."}

    job_skill_uris = set(job_requirements.keys())

    # ==========================================
    # PHASE 2: WEIGHTED ADAMIC MATH EXECUTION
    # ==========================================
    
    matched_uris = job_skill_uris.intersection(user_skill_uris)
    missing_uris = job_skill_uris.difference(user_skill_uris)

    matched_weight_sum = sum(job_requirements[uri] for uri in matched_uris)
    total_required_weight_sum = sum(job_requirements.values())

    match_score = (matched_weight_sum / total_required_weight_sum) if total_required_weight_sum > 0 else 0

    return {
        'job_title': job.job_title,
        'match_score': round(match_score * 100, 2),
        'matched_count': len(matched_uris),
        'total_required': len(job_skill_uris),
        'missing_count': len(missing_uris),
        'missing_skill_uris': list(missing_uris), # The exact gaps Dijkstra needs
        'user_skill_uris': list(user_skill_uris)  # The exact starting points Dijkstra needs
    }

def calculate_learning_paths(user_skill_uris, missing_skill_uris):
    """
    Phase 3 Math: Dijkstra's Pathfinding with Virtual Node Optimization.
    Calculates the lowest cognitive-cost route to each missing skill independently.
    """
    if graph_builder.ACTIVE_GRAPH is None:
        return {"error": "Graph engine is offline. Ensure NetworkX is loaded into RAM."}

    G = graph_builder.ACTIVE_GRAPH
    learning_paths = []
    
    # 1. Instantiate the Virtual Source Node
    # Using a UUID ensures thread safety if multiple users query the API at the same time
    virtual_node_id = f"VIRTUAL_USER_{uuid.uuid4()}"
    
    try:
        G.add_node(virtual_node_id)
        
        # 2. Wire the Virtual Node to the user's existing knowledge
        # The cost is 0.0 because accessing already-learned information is "free"
        print("\n---  GRAPH DIAGNOSTICS ---")
        connected_starts = 0

        for skill in user_skill_uris:
            if skill in G:
                G.add_edge(virtual_node_id, skill, weight=0.0)
                connected_starts += 1

                # Check how many 'roads' connect to this starting city
                degree = G.degree(skill)
                # Print just the end of the URI so it's readable in the terminal
                short_uri = skill.split('/')[-1]
                print(f" STARTING SKILL: {short_uri} | Edges in Graph: {degree}")
            else:
                print(f" NOT IN GRAPH: {skill}")

        print(f"Total starting points successfully wired: {connected_starts}")

        #debug check
        # Check a few of the target gaps to see if they are islands too
        print("--- TARGET GAPS ---")
        for target_gap in missing_skill_uris[:3]: # Just check the first 3 to keep it clean
            if target_gap in G:
                degree = G.degree(target_gap)
                short_uri = target_gap.split('/')[-1]
                print(f" TARGET SKILL: {short_uri} | Edges in Graph: {degree}")
        print("----------------------------\n")

        # 3. Execute Dijkstra for each specific gap
        for target_gap in missing_skill_uris:
            
            # Failsafe: Ensure the target actually exists in the NetworkX graph
            if target_gap not in G:
                continue

            try:
                # The mathematical core: routing based strictly on the Adamic edge weights
                path = nx.dijkstra_path(G, source=virtual_node_id, target=target_gap, weight='weight')
                path_cost = nx.dijkstra_path_length(G, source=virtual_node_id, target=target_gap, weight='weight')

                # Strip the Virtual Node from the output so the UI only receives actual ESCO skills
                clean_path = path[1:] 

                learning_paths.append({
                    "target_gap_uri": target_gap,
                    "optimal_path_uris": clean_path,
                    "total_cognitive_cost": round(path_cost, 2),
                    "status": "Path Found"
                })

            except nx.NetworkXNoPath:
                # The "Direct Study" Fallback for isolated skills across disconnected domains
                learning_paths.append({
                    "target_gap_uri": target_gap,
                    "optimal_path_uris": [target_gap],
                    "total_cognitive_cost": 999.0,
                    "status": "Direct Study Required - No stepping stones available."
                })

    finally:
        # 4. CRITICAL: Destroy the Virtual Node
        # The finally block guarantees this executes even if the algorithm crashes midway,
        # preventing your master graph in RAM from becoming corrupted with ghost nodes.
        if G.has_node(virtual_node_id):
            G.remove_node(virtual_node_id)

    return learning_paths