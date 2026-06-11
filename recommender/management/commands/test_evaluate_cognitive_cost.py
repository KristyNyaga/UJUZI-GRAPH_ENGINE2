import random
import uuid
import networkx as nx
from django.core.management.base import BaseCommand
from recommender import graph_builder

class Command(BaseCommand):
    help = 'Executes the Cognitive Cost Optimization Test (Phase 3).'

    def calculate_path_cost(self, graph, path):
        """Helper function to calculate the true Adamic cost of any given path."""
        cost = 0.0
        # Iterate through the path and sum the exact edge weights
        for i in range(len(path) - 1):
            cost += graph[path[i]][path[i+1]]['weight']
        return cost

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("Initializing Cognitive Cost Optimization Test..."))

        # 1. Boot the NetworkX Engine into RAM
        graph_builder.build_memory_graph()
        G = graph_builder.ACTIVE_GRAPH

        if G is None or G.number_of_nodes() == 0:
            self.stdout.write(self.style.ERROR("Graph failed to load."))
            return

        # 2. Define the User's Baseline (e.g., standard Junior Web Developer skills)
        # You can swap these URIs with any array you extracted from Jupyter
        user_skill_uris = [
            'http://data.europa.eu/esco/skill/209a5498-3449-4689-8ed9-bd08cab4fd78',
            'http://data.europa.eu/esco/skill/21d2f96d-35f7-4e3f-9745-c533d2dd6e97', 
            'http://data.europa.eu/esco/skill/59ea80e1-463a-4dba-82c6-d0b6d577d532', 
            'http://data.europa.eu/esco/skill/6014921e-1d25-4039-adc2-04852d61880e', 
            'http://data.europa.eu/esco/skill/7111b95d-0ce3-441a-9d92-4c75d05c4388'
        ]

        # 3. Anchor the Virtual Node
        virtual_node_id = f"VIRTUAL_TESTER_{uuid.uuid4()}"
        G.add_node(virtual_node_id)
        
        valid_starts = 0
        for skill in user_skill_uris:
            if skill in G:
                G.add_edge(virtual_node_id, skill, weight=0.0)
                valid_starts += 1

        if valid_starts == 0:
            self.stdout.write(self.style.ERROR("None of the starting skills exist in the graph. Check your URIs."))
            G.remove_node(virtual_node_id)
            return

        # 4. Select 50 Random Target Gaps
        # 4. Select Random Target Gaps (STRICTLY FROM THE REACHABLE CONTINENT)
        # nx.descendants finds every single node that can physically be reached from the virtual node
        reachable_nodes = list(nx.descendants(G, virtual_node_id))
        
        # Filter out the starting skills themselves
        possible_targets = [n for n in reachable_nodes if n not in user_skill_uris]
        
        SAMPLE_SIZE = 50
        
        # Failsafe: If the reachable continent has fewer than 50 skills, shrink the test size
        if len(possible_targets) < SAMPLE_SIZE:
            self.stdout.write(self.style.WARNING(f"Only found {len(possible_targets)} reachable targets. Adjusting sample size."))
            SAMPLE_SIZE = len(possible_targets)
            
        if SAMPLE_SIZE == 0:
            self.stdout.write(self.style.ERROR("The starting skills form a completely closed loop. No external targets exist."))
            G.remove_node(virtual_node_id)
            return
            
        target_gaps = random.sample(possible_targets, SAMPLE_SIZE)
        
        # --- METRICS TRACKING ---
        total_unweighted_cost = 0.0
        total_weighted_cost = 0.0
        optimization_wins = 0
        golden_tickets = 0 # Cases where Dijkstra took MORE hops but cost LESS

        self.stdout.write(self.style.WARNING(f"\nRacing Algorithms across {SAMPLE_SIZE} target gaps...\n"))

        try:
            valid_tests = 0

            for target in target_gaps:
                try:
                    # ALGORITHM 1: Naive Shortest Path (Fewest physical hops)
                    unweighted_path = nx.shortest_path(G, source=virtual_node_id, target=target)
                    unweighted_hops = len(unweighted_path) - 2 # Subtract virtual node and target
                    unweighted_true_cost = self.calculate_path_cost(G, unweighted_path)

                    # ALGORITHM 2: Engine's Weighted Dijkstra (Lowest cognitive cost)
                    weighted_path = nx.dijkstra_path(G, source=virtual_node_id, target=target, weight='weight')
                    weighted_hops = len(weighted_path) - 2
                    weighted_true_cost = self.calculate_path_cost(G, weighted_path)

                    valid_tests += 1
                    total_unweighted_cost += unweighted_true_cost
                    total_weighted_cost += weighted_true_cost

                    # Evaluate the Delta
                    cost_saved = unweighted_true_cost - weighted_true_cost
                    
                    if cost_saved > 0.01:
                        optimization_wins += 1
                        
                        # Did it take the "longer but easier" route?
                        if weighted_hops > unweighted_hops:
                            golden_tickets += 1
                            self.stdout.write(self.style.SUCCESS(f"[GOLDEN ROUTE FOUND] Saved {cost_saved:.2f} cost by taking {weighted_hops - unweighted_hops} extra stepping stones!"))
                    
                except nx.NetworkXNoPath:
                    # It's an island, safely skip it for this mathematical evaluation
                    continue

            # --- FINAL THESIS REPORT ---
            if valid_tests == 0:
                self.stdout.write(self.style.ERROR("All tested targets were islands. Run again."))
                return

            avg_unweighted = total_unweighted_cost / valid_tests
            avg_weighted = total_weighted_cost / valid_tests
            overall_reduction = ((avg_unweighted - avg_weighted) / avg_unweighted) * 100 if avg_unweighted > 0 else 0

            self.stdout.write(self.style.SUCCESS("\n========================================================"))
            self.stdout.write(self.style.SUCCESS("    PHASE 3: COGNITIVE COST OPTIMIZATION RESULTS        "))
            self.stdout.write(self.style.SUCCESS("========================================================"))
            self.stdout.write(f"Valid Paths Found:      {valid_tests} / {SAMPLE_SIZE}")
            self.stdout.write(f"Adamic Dijkstra Wins:   {optimization_wins} times (Found a cheaper route)")
            self.stdout.write(f"Longer but Easier:      {golden_tickets} times (Took more hops to lower cost)")
            self.stdout.write("--------------------------------------------------------")
            self.stdout.write(f"Avg Unweighted Cost:    {avg_unweighted:.2f} per path")
            self.stdout.write(f"Avg Weighted Cost:      {avg_weighted:.2f} per path")
            self.stdout.write("--------------------------------------------------------")
            self.stdout.write(self.style.WARNING(f"TOTAL COGNITIVE SAVINGS: {overall_reduction:.2f}% Cost Reduction"))
            self.stdout.write(self.style.SUCCESS("========================================================\n"))

        finally:
            # 5. Destroy the Virtual Node
            if G.has_node(virtual_node_id):
                G.remove_node(virtual_node_id)