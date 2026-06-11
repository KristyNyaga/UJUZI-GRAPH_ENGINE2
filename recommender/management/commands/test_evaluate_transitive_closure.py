from django.core.management.base import BaseCommand
from recommender.models import EscoSkill
from recommender import graph_builder
import networkx as nx

class Command(BaseCommand):
    help = 'Executes the Phase 1 Transitive Closure Validation Test.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Initializing Phase 1: Transitive Closure Test..."))

        # 1. Boot the NetworkX Engine into RAM
        graph_builder.build_memory_graph()
        G = graph_builder.ACTIVE_GRAPH
        
        if G is None:
            self.stdout.write(self.style.ERROR("Graph failed to load."))
            return

        # ==========================================
        # CONFIGURATION: THE GRANULAR LEAF SKILL
        # ==========================================
        # We need a highly specific "narrow" skill to test if it successfully climbs the tree.
        # Example: "develop web applications using Django" or similar granular tech skill.
        # I am using one of the leaf nodes (Degree: 1) from your previous diagnostics.
        # TARGET_LEAF_URI = "http://data.europa.eu/esco/skill/59ea80e1-463a-4dba-82c6-d0b6d577d532" #technical drawings
        # TARGET_LEAF_URI = "http://data.europa.eu/esco/skill/209a5498-3449-4689-8ed9-bd08cab4fd78" #engineering principles 
        TARGET_LEAF_URI = "http://data.europa.eu/esco/skill/6a899482-8bcf-40ca-ae67-579a1cc467ab" #manage engineering project 
        #TARGET_LEAF_URI = "http://data.europa.eu/esco/isced-f/00" #generic programmes
        
        leaf_skill = EscoSkill.objects.filter(skill_uri=TARGET_LEAF_URI).first()
        if not leaf_skill:
            self.stdout.write(self.style.ERROR(f"Could not find leaf skill in DB: {TARGET_LEAF_URI}"))
            return

        self.stdout.write(self.style.SUCCESS(f"\n[INPUT] Granular Skill Anchored: '{leaf_skill.preferred_label}'"))
        self.stdout.write("--------------------------------------------------------")

        # 2. Execute Targeted Transitive Closure (k=1)
        try:
            inferred_uris = []
            
            # G.successors() looks at all immediate neighbors connected to the leaf node
            for neighbor_uri in G.successors(TARGET_LEAF_URI):
                # We pull the specific edge data between the leaf and this neighbor
                edge_data = G.get_edge_data(TARGET_LEAF_URI, neighbor_uri)
                
                # We strictly enforce the upward inference based on your custom label
                if edge_data and edge_data.get('direction') == 'up':
                    inferred_uris.append(neighbor_uri)

            total_inferred = len(inferred_uris)
            
        except nx.NetworkXError as e:
            self.stdout.write(self.style.ERROR(f"Graph Error: {e}"))
            return

        # 3. Translate URIs back to readable names
        inferred_skills = []
        for uri in inferred_uris:
            obj = EscoSkill.objects.filter(skill_uri=uri).first()
            name = obj.preferred_label if obj else uri.split('/')[-1]
            inferred_skills.append(name)

        # 4. Print Thesis Report
        self.stdout.write(self.style.SUCCESS("========================================================"))
        self.stdout.write(self.style.SUCCESS("    PHASE 1: TRANSITIVE CLOSURE (PROFILE EXPANSION)     "))
        self.stdout.write(self.style.SUCCESS("========================================================"))
        self.stdout.write(f"Explicit Knowledge: 1 skill")
        self.stdout.write(f"Implicit Knowledge: {total_inferred} broader concepts inferred")
        self.stdout.write("--------------------------------------------------------")
        
        if total_inferred == 0:
            self.stdout.write(self.style.ERROR("FAIL: Engine inferred 0 skills. Check edge direction or ESCO broader/narrower mappings."))
        elif total_inferred > 50:
            self.stdout.write(self.style.ERROR(f"FAIL: Engine inferred {total_inferred} skills. Your graph is likely UNDIRECTED and "
                                               "hallucinating lateral connections. It must only traverse UP."))
        else:
            self.stdout.write(self.style.SUCCESS("SUCCESS: Logical Profile Expansion Achieved."))
            self.stdout.write("\n  INFERRED FOUNDATIONAL KNOWLEDGE:")
            for rank, skill_name in enumerate(inferred_skills, start=1):
                self.stdout.write(f"     {rank:02d}. {skill_name}")
            
        self.stdout.write(self.style.SUCCESS("========================================================\n"))