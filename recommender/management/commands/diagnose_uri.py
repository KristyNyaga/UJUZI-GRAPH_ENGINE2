from django.core.management.base import BaseCommand
from recommender.models import EscoSkill, SkillHierarchy
from recommender import graph_builder

class Command(BaseCommand):
    help = 'Traces a failing URI through the Postgres-to-NetworkX pipeline.'

    def handle(self, *args, **options):
        # Paste ONE of your failing URIs here
        FAILING_URI = "http://data.europa.eu/esco/skill/59ea80e1-463a-4dba-82c6-d0b6d577d532" #technical drawings
        
        self.stdout.write(self.style.WARNING(f"Diagnostic Trace for: {FAILING_URI}\n"))

        # --- CHECK 1: Is the Node in Postgres? ---
        node = EscoSkill.objects.filter(skill_uri=FAILING_URI).first()
        if not node:
            self.stdout.write(self.style.ERROR("[FAIL] Node is NOT in Postgres. It never imported from the CSV."))
            return
        self.stdout.write(self.style.SUCCESS(f"[PASS] Node found in Postgres: '{node.preferred_label}'"))

        # --- CHECK 2: Are the Edges in Postgres? ---
        db_edges = SkillHierarchy.objects.filter(specific_skill=node)
        db_edge_count = db_edges.count()
        if db_edge_count == 0:
            self.stdout.write(self.style.ERROR("[FAIL] Postgres shows 0 broader skills. The CSV import script skipped the hierarchy relationships for this node."))
            return
        
        self.stdout.write(self.style.SUCCESS(f"[PASS] Postgres found {db_edge_count} broader skill relationships."))
        for edge in db_edges:
            self.stdout.write(f"       -> Broader URI in DB: {edge.broader_skill.skill_uri}")

        # --- CHECK 3: Are the Edges in NetworkX (RAM)? ---
        graph_builder.build_memory_graph()
        G = graph_builder.ACTIVE_GRAPH
        
        if FAILING_URI not in G:
            self.stdout.write(self.style.ERROR("[FAIL] Node is in Postgres, but failed to load into NetworkX."))
            return
            
        # Check successors (since your edges are directed 'up')
        ram_edges = list(G.successors(FAILING_URI))
        
        if len(ram_edges) == 0:
            self.stdout.write(self.style.ERROR("[FAIL] Edges are in Postgres, but failed to load into NetworkX. Check your graph_builder.py loop."))
        else:
            self.stdout.write(self.style.SUCCESS(f"[PASS] NetworkX found {len(ram_edges)} upward edges in RAM."))
            for target in ram_edges:
                edge_data = G.get_edge_data(FAILING_URI, target)
                self.stdout.write(f"       -> NetworkX Edge: {target} | Data: {edge_data}")

        self.stdout.write(self.style.WARNING("\nTrace Complete."))