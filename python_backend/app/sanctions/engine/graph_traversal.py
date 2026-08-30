from typing import Dict, List, Any, Set, Tuple, Optional


class BeneficialOwnershipGraph:
    """
    Graph Traversal Engine for the OFAC 50%-Rule and Affiliate Resolution (E4-S4).
    Computes cumulative aggregated ownership across multi-tier shareholding paths.
    """

    def __init__(self):
        # Adjacency list: parent -> list of (child, percentage, is_verified)
        self.edges: Dict[str, List[Tuple[str, float, bool]]] = {}
        # Sanctioned status: entity -> (is_sanctioned, matched_entry_name, program)
        self.sanctioned_nodes: Dict[str, Dict[str, Any]] = {}

    def add_edge(self, parent: str, child: str, percentage: float, is_verified: bool = True) -> None:
        p_clean = parent.strip().upper()
        c_clean = child.strip().upper()
        if p_clean not in self.edges:
            self.edges[p_clean] = []
        # Update if edge already exists, else append
        for idx, (c, _, _) in enumerate(self.edges[p_clean]):
            if c == c_clean:
                self.edges[p_clean][idx] = (c_clean, percentage, is_verified)
                return
        self.edges[p_clean].append((c_clean, percentage, is_verified))


    def mark_sanctioned(self, entity_name: str, program: str = "OFAC-SDN", match_id: Optional[str] = None) -> None:
        clean_name = entity_name.strip().upper()
        self.sanctioned_nodes[clean_name] = {
            "is_sanctioned": True,
            "program": program,
            "match_id": match_id
        }

    def compute_cumulative_ownership(self, target_entity: str) -> Dict[str, Any]:
        """
        Traverses all parent shareholding chains to find cumulative ownership
        held by sanctioned parties in target_entity.
        """
        target = target_entity.strip().upper()

        # Find all upstream owners and paths to target_entity
        all_paths: List[Dict[str, Any]] = []
        sanctioned_contributions: Dict[str, float] = {}
        has_unverified_branch = False

        # Invert edges for upstream traversal (child -> parents)
        incoming_edges: Dict[str, List[Tuple[str, float, bool]]] = {}
        for parent, children in self.edges.items():
            for child, pct, verified in children:
                if child not in incoming_edges:
                    incoming_edges[child] = []
                incoming_edges[child].append((parent, pct, verified))

        def dfs_traverse(current_node: str, current_path: List[Tuple[str, float]], current_product: float, visited: Set[str]):
            nonlocal has_unverified_branch

            # If current node is sanctioned, record the path and effective ownership
            if current_node in self.sanctioned_nodes:
                sanctioned_info = self.sanctioned_nodes[current_node]
                all_paths.append({
                    "sanctioned_owner": current_node,
                    "program": sanctioned_info.get("program", "OFAC-SDN"),
                    "path": [p[0] for p in current_path] + [current_node],
                    "effective_ownership_pct": round(current_product * 100.0, 2)
                })
                sanctioned_contributions[current_node] = sanctioned_contributions.get(current_node, 0.0) + (current_product * 100.0)

            # Traverse upstream to parents of current_node
            for parent, pct, verified in incoming_edges.get(current_node, []):
                if not verified:
                    has_unverified_branch = True

                if parent not in visited:
                    edge_fraction = pct / 100.0 if pct > 1.0 else pct
                    dfs_traverse(
                        parent,
                        current_path + [(current_node, pct)],
                        current_product * edge_fraction,
                        visited | {parent}
                    )

        # Start traversal from target entity
        dfs_traverse(target, [], 1.0, {target})

        total_sanctioned_ownership = round(sum(sanctioned_contributions.values()), 2)
        is_blocked = total_sanctioned_ownership >= 50.0

        if is_blocked:
            status = "BLOCKED_BY_50_PERCENT_RULE"
        elif total_sanctioned_ownership > 0.0:
            status = "RESTRICTED_AFFILIATE_EXPOSURE"
        elif has_unverified_branch:
            status = "UNKNOWN_EXPOSURE"
        else:
            status = "CLEAN"

        return {
            "target_entity": target,
            "total_sanctioned_ownership_pct": total_sanctioned_ownership,
            "is_blocked_by_50_percent_rule": is_blocked,
            "status": status,
            "has_unverified_branch": has_unverified_branch,
            "contributing_sanctioned_parties": sanctioned_contributions,
            "ownership_paths": all_paths,
            "rule_reference": "OFAC 50% Rule (50 Percent Aggregate Sanctions Test)"
        }
