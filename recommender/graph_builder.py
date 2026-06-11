# This script will pull the data from Postgres and construct the active memory graph.
# Skill Ontology
import networkx as nx
from .models import EscoSkill, SkillHierarchy
import logging

logger = logging.getLogger(__name__)

# This is our global variable that will hold the active graph in RAM
ACTIVE_GRAPH = None

""" def build_memory_graph():
    global ACTIVE_GRAPH
    ACTIVE_GRAPH = nx.DiGraph() # DiGraph means Directed Graph
    
    logger.warning("Initializing NetworkX Engine. Loading nodes from PostgreSQL...")
    
    # 1. Load Nodes and Weights
    skills = EscoSkill.objects.all()
    for skill in skills:

        # THE FIX: Intercept the database NULL and force it into a float
        safe_weight = skill.adamic_adar_weight if skill.adamic_adar_weight is not None else 999.0
        ACTIVE_GRAPH.add_node(
            skill.skill_uri, 
            label=skill.preferred_label,
            weight=safe_weight
        )
        
    logger.warning(f"Loaded {ACTIVE_GRAPH.number_of_nodes()} nodes into RAM.")
    
    # 2. Load Edges (Hierarchy)
    # edges = SkillHierarchy.objects.all()

    # CRITICAL: We must use select_related so we can access the URIs without crashing the database
    edges = SkillHierarchy.objects.select_related('specific_skill', 'broader_skill').all()

    # The mathematically audited functional median (Degree >= 2)
    SAFE_MEDIAN_WEIGHT = 0.5581

    for edge in edges:
        
        # Extract the actual string URIs
        parent_uri = edge.broader_skill.skill_uri
        child_uri = edge.specific_skill.skill_uri
        
        # We add the edge from parent to child. 
        # We also assign the Adamic weight of the destination node as the 'cost' of the edge.
        # child_weight = ACTIVE_GRAPH.nodes[edge.specific_skill_id].get('weight', SAFE_MEDIAN_WEIGHT) # Fallback to median if something is wrong with the node weight
        # parent_weight = ACTIVE_GRAPH.nodes[edge.broader_skill_id].get('weight', SAFE_MEDIAN_WEIGHT)

        # Safely get weights using the URI. Use .get() on the graph nodes to prevent KeyErrors
        child_weight = ACTIVE_GRAPH.nodes.get(child_uri, {}).get('weight', SAFE_MEDIAN_WEIGHT)
        parent_weight = ACTIVE_GRAPH.nodes.get(parent_uri, {}).get('weight', SAFE_MEDIAN_WEIGHT)

        # We keep the penalty at 1.0 to respect pure Adamic cost without warping the graph
        BACKTRACK_PENALTY = 1.0 
        backtrack_weight = parent_weight * BACKTRACK_PENALTY 
        # backtrack_discount = parent_weight * 0.5 # Alternative: Discount the parent weight to encourage backtracking
        
        # Path 1: Specializing (Broader -> Specific)
        ACTIVE_GRAPH.add_edge(
            parent_uri, 
            child_uri, 
            weight=child_weight, # Dijkstra will use this cost!
            direction='down'
        )

        # Path 2: Generalizing (Specific -> Broader)
        ACTIVE_GRAPH.add_edge(
            child_uri, 
            parent_uri, 
            weight=backtrack_weight,
            direction='up'
        )
        
    logger.warning(f"Loaded {ACTIVE_GRAPH.number_of_edges()} edges into RAM. Engine Ready!! ") """

def build_memory_graph():
    global ACTIVE_GRAPH
    print("Initializing NetworkX Engine. Loading nodes from PostgreSQL...")
    
    ACTIVE_GRAPH = nx.DiGraph()
    SAFE_MEDIAN_WEIGHT = 0.5581

    # ==========================================
    # STEP 1: LOAD NODES (Using String URIs)
    # ==========================================
    skills = EscoSkill.objects.all()
    for skill in skills:
        # We must assign the weight during node creation, falling back to median if None
        node_weight = skill.adamic_adar_weight if skill.adamic_adar_weight is not None else SAFE_MEDIAN_WEIGHT
        
        # CRITICAL: The node's ID in NetworkX MUST be the string URI
        ACTIVE_GRAPH.add_node(skill.skill_uri, weight=node_weight)
        
    print(f"Loaded {ACTIVE_GRAPH.number_of_nodes()} nodes into RAM.")

    # ==========================================
    # STEP 2: LOAD EDGES (Using String URIs)
    # ==========================================
    edges = SkillHierarchy.objects.select_related('specific_skill', 'broader_skill').all()
    
    for edge in edges:
        parent_uri = edge.broader_skill.skill_uri
        child_uri = edge.specific_skill.skill_uri
        
        # Pull weights from the nodes we just created in Step 1
        child_weight = ACTIVE_GRAPH.nodes.get(child_uri, {}).get('weight', SAFE_MEDIAN_WEIGHT)
        parent_weight = ACTIVE_GRAPH.nodes.get(parent_uri, {}).get('weight', SAFE_MEDIAN_WEIGHT)

        # Path 1: Specializing (Broader -> Specific) - Direction DOWN
        ACTIVE_GRAPH.add_edge(
            parent_uri, 
            child_uri, 
            weight=child_weight, 
            direction='down'
        )

        # Path 2: Generalizing (Specific -> Broader) - Direction UP
        ACTIVE_GRAPH.add_edge(
            child_uri, 
            parent_uri, 
            weight=parent_weight,
            direction='up'
        )

    print(f"Loaded {ACTIVE_GRAPH.number_of_edges()} edges into RAM. Engine Ready!!")