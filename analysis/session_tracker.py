"""Session tracker with coverage tracking for audit sessions."""

import json
import threading
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class SessionCoverage:
    """Track coverage statistics for a session."""
    visited_nodes: set[str] = field(default_factory=set)
    visited_cards: set[str] = field(default_factory=set)
    total_nodes: int = 0
    total_cards: int = 0
    # Per-node/card visit counts
    node_visit_counts: dict[str, int] = field(default_factory=dict)
    card_visit_counts: dict[str, int] = field(default_factory=dict)
    # Known IDs to bound coverage
    known_node_ids: set[str] = field(default_factory=set)
    known_card_ids: set[str] = field(default_factory=set)
    # New fields for enhanced coverage
    node_card_mapping: dict[str, list[str]] = field(default_factory=dict)  # node_id -> [card_paths]
    visited_cards_per_node: dict[str, set[str]] = field(default_factory=dict) # node_id -> {visited_card_paths}
    
    
    def add_node(self, node_id: str):
        """Mark a node as visited."""
        self.visited_nodes.add(node_id)
        self.node_visit_counts[node_id] = int(self.node_visit_counts.get(node_id, 0)) + 1
    
    def add_card(self, card_id: str):
        """Mark a card as visited."""
        self.visited_cards.add(card_id)
        self.card_visit_counts[card_id] = int(self.card_visit_counts.get(card_id, 0)) + 1
    
    def get_stats(self) -> dict[str, Any]:
        """Get coverage statistics bounded to known IDs to avoid >100%."""
        # Default totals
        nodes_total = len(self.known_node_ids) if self.known_node_ids else self.total_nodes
        cards_total = len(self.known_card_ids) if self.known_card_ids else self.total_cards
        # Bound visited to known sets when available
        nodes_visited = len(self.visited_nodes & self.known_node_ids) if self.known_node_ids else len(self.visited_nodes)
        cards_visited = len(self.visited_cards & self.known_card_ids) if self.known_card_ids else len(self.visited_cards)
        
        def pct(a: int, b: int) -> float:
            return round((a / b * 100.0) if b else 0.0, 1)
        
        return {
            'nodes': {
                'visited': nodes_visited,
                'total': nodes_total,
                'percent': pct(nodes_visited, nodes_total)
            },
            'cards': {
                'visited': cards_visited,
                'total': cards_total,
                'percent': pct(cards_visited, cards_total)
            },
            'visited_node_ids': list(self.visited_nodes),
            'visited_card_ids': list(self.visited_cards),
            'node_visit_counts': dict(self.node_visit_counts)
        }
    
    def get_node_coverage(self, node_id: str) -> dict:
        """
        Calculates coverage for a specific node based on its associated code cards.
        """
        all_cards_for_node = self.node_card_mapping.get(node_id, [])
        visited_cards_for_node = self.visited_cards_per_node.get(node_id, set())

        total_cards = len(all_cards_for_node)
        visited_cards = len(visited_cards_for_node)
        
        coverage_percent = (visited_cards / total_cards * 100) if total_cards > 0 else 100
        unvisited_cards_count = total_cards - visited_cards
        
        # Get specific unvisited card paths
        unvisited_card_paths = [
            card_path for card_path in all_cards_for_node
            if card_path not in visited_cards_for_node
        ]

        return {
            'total_cards': total_cards,
            'visited_cards': visited_cards,
            'coverage_percent': round(coverage_percent, 1),
            'unvisited_cards_count': unvisited_cards_count,
            'unvisited_card_paths': unvisited_card_paths,
            'is_fully_analyzed': (total_cards > 0 and unvisited_cards_count == 0)
        }

    def get_stats(self) -> dict[str, Any]:
        """Get coverage statistics bounded to known IDs and enhanced with card-based node insights."""
        # --- Existing overall stats calculation ---
        nodes_total = len(self.known_node_ids) if self.known_node_ids else self.total_nodes
        cards_total = len(self.known_card_ids) if self.known_card_ids else self.total_cards 
        
        nodes_visited = len(self.visited_nodes & self.known_node_ids) if self.known_node_ids else len(self.visited_nodes)
        cards_visited = len(self.visited_cards & self.known_card_ids) if self.known_card_ids else len(self.visited_cards)
        
        def pct(a: int, b: int) -> float:
            return round((a / b * 100.0) if b else 0.0, 1)
        
        overall_stats = {
            'nodes': {
                'visited': nodes_visited,
                'total': nodes_total,
                'percent': pct(nodes_visited, nodes_total)
            },
            'cards': {
                'visited': cards_visited,
                'total': cards_total,
                'percent': pct(cards_visited, cards_total)
            },
            'visited_node_ids': list(self.visited_nodes),
            'visited_card_ids': list(self.visited_cards),
            'node_visit_counts': dict(self.node_visit_counts)
        }
        # --- End existing overall stats calculation ---

        # --- New enhanced card-based node insights ---
        high_value_unvisited_targets = []
        fully_analyzed_components = []

        # Aggregate all node coverage data
        all_node_coverage_data = []
        for node_id in self.node_card_mapping.keys(): # Iterate over nodes that have associated cards
            node_cov_data = self.get_node_coverage(node_id) # This method is from Phase 2
            
            # Only include nodes that actually have cards associated
            if node_cov_data['total_cards'] > 0:
                all_node_coverage_data.append({
                    'node_id': node_id,
                    'total_cards': node_cov_data['total_cards'],
                    'visited_cards': node_cov_data['visited_cards'],
                    'coverage_percent': node_cov_data['coverage_percent'],
                    'unvisited_cards_count': node_cov_data['unvisited_cards_count'],
                    'is_fully_analyzed': node_cov_data['is_fully_analyzed']
                })
        
        # Populate high_value_unvisited_targets
        # Filter for nodes with unvisited cards and sort by unvisited_cards_count descending
        unvisited_candidates = sorted(
            [n for n in all_node_coverage_data if n['unvisited_cards_count'] > 0],
            key=lambda x: x['unvisited_cards_count'],
            reverse=True
        )
        for target in unvisited_candidates[:5]: # Top 5 high-value targets
            high_value_unvisited_targets.append({
                'node_id': target['node_id'],
                'unvisited_cards': target['unvisited_cards_count'],
                'total_cards': target['total_cards'],
                'coverage_percent': target['coverage_percent']
            })
        
        # Populate fully_analyzed_components
        # Filter for nodes where all cards are visited
        fully_analyzed_candidates = sorted(
            [n for n in all_node_coverage_data if n['is_fully_analyzed']],
            key=lambda x: x['node_id'] # Sort alphabetically or by some other criteria if preferred
        )
        for component in fully_analyzed_candidates[:5]: # Top 5 fully analyzed components
            fully_analyzed_components.append({
                'node_id': component['node_id'],
                'visited_cards': component['visited_cards'],
                'total_cards': component['total_cards']
            })

        overall_stats['enhanced_coverage'] = {
            'high_value_unvisited_targets': high_value_unvisited_targets,
            'fully_analyzed_components': fully_analyzed_components
        }

        return overall_stats
    
    def get_node_coverage(self, node_id: str) -> dict:
        """
        Calculates coverage for a specific node based on its associated code cards.
        """
        all_cards_for_node = self.node_card_mapping.get(node_id, [])
        visited_cards_for_node = self.visited_cards_per_node.get(node_id, set())

        total_cards = len(all_cards_for_node)
        visited_cards = len(visited_cards_for_node)
        
        coverage_percent = (visited_cards / total_cards * 100) if total_cards > 0 else 100
        unvisited_cards_count = total_cards - visited_cards
        
        # Get specific unvisited card paths
        unvisited_card_paths = [
            card_path for card_path in all_cards_for_node
            if card_path not in visited_cards_for_node
        ]

        return {
            'total_cards': total_cards,
            'visited_cards': visited_cards,
            'coverage_percent': round(coverage_percent, 1),
            'unvisited_cards_count': unvisited_cards_count,
            'unvisited_card_paths': unvisited_card_paths,
            'is_fully_analyzed': (total_cards > 0 and unvisited_cards_count == 0)
        }


class SessionTracker:
    """Track an audit session including coverage, investigations, and planning."""
    
    def __init__(self, session_dir: Path, session_id: str):
        """Initialize session tracker.
        
        Args:
            session_dir: Directory to store session data
            session_id: Unique session identifier
        """
        self.session_dir = Path(session_dir)
        self.session_id = session_id
        self.session_file = self.session_dir / f"{session_id}.json"
        self.lock = threading.Lock()
        
        # Initialize or load session data
        self.session_data = self._load_or_init()
        
        # Initialize coverage tracker
        self.coverage = SessionCoverage()
        if 'coverage' in self.session_data:
            cov_data = self.session_data['coverage']
            self.coverage.visited_nodes = set(cov_data.get('visited_node_ids', []))
            self.coverage.visited_cards = set(cov_data.get('visited_card_ids', []))
            self.coverage.total_nodes = cov_data.get('nodes', {}).get('total', 0)
            self.coverage.total_cards = cov_data.get('cards', {}).get('total', 0)
    
    def _load_or_init(self) -> dict[str, Any]:
        """Load existing session or initialize new one."""
        self.session_dir.mkdir(parents=True, exist_ok=True)
        
        if self.session_file.exists():
            try:
                with open(self.session_file) as f:
                    return json.load(f)
            except Exception:
                pass
        
        # Initialize new session
        return {
            'session_id': self.session_id,
            'start_time': datetime.now().isoformat(),
            'status': 'active',
            'models': {},
            'investigations': [],
            'planning_history': [],
            'token_usage': {},
            'coverage': {}
        }
    
    def set_models(self, scout_model: str, strategist_model: str):
        """Set the models being used."""
        self.session_data['models'] = {
            'scout': scout_model,
            'strategist': strategist_model
        }
        self._save()
    
    def initialize_coverage(self, graphs_dir: Path, manifest_dir: Path):
        """Initialize coverage tracking by counting total nodes and cards.
        
        Args:
            graphs_dir: Directory containing graph files
            manifest_dir: Directory containing manifest files
        """
        # Count nodes from graphs and record known IDs
        total_nodes = 0
        all_card_paths_from_nodes = set() # To populate known_card_ids and node_card_mapping
        if graphs_dir.exists():
            for graph_file in graphs_dir.glob("graph_*.json"):
                try:
                    with open(graph_file) as f:
                        graph_data = json.load(f)
                        nodes = graph_data.get('nodes', [])
                        total_nodes += len(nodes)
                        for n in nodes or []:
                            nid = n.get('id')
                            if nid is not None:
                                self.coverage.known_node_ids.add(str(nid))
                                
                                # Populate node_card_mapping and collect card paths
                                artifacts = n.get('artifacts', [])
                                node_card_paths = []
                                for artifact in artifacts:
                                    if artifact.get('type') == 'code_card' and 'path' in artifact:
                                        card_path = artifact['path']
                                        node_card_paths.append(card_path)
                                        all_card_paths_from_nodes.add(card_path)
                                if node_card_paths:
                                    self.coverage.node_card_mapping[str(nid)] = node_card_paths

                except Exception:
                    pass
        
        # Now populate known_card_ids from collected card paths from artifacts
        self.coverage.known_card_ids.update(all_card_paths_from_nodes)

        # Count cards from manifest (existing logic, potentially redundant with new artifact-based counting for total_cards)
        total_cards = 0
        manifest_file = manifest_dir / "manifest.json" if manifest_dir.exists() else None
        if manifest_file and manifest_file.exists():
            try:
                with open(manifest_file) as f:
                    manifest_data = json.load(f)
                    # Try both formats - num_cards or files array
                    if 'num_cards' in manifest_data:
                        total_cards = manifest_data['num_cards']
                    elif 'files' in manifest_data:
                        total_cards = len(manifest_data['files'])
            except Exception:
                pass
        
        # Build known card IDs and file->cards mapping for accurate tracking (existing logic)
        try:
            self._file_to_cards: dict[str, list[str]] = {}
            cards_jsonl = manifest_dir / 'cards.jsonl'
            if cards_jsonl.exists():
                with open(cards_jsonl) as f:
                    for line in f:
                        try:
                            card = json.loads(line)
                            cid = card.get('id')
                            rel = card.get('relpath')
                            if cid:
                                self.coverage.known_card_ids.add(str(cid)) # Add to known_card_ids from manifest as well
                            if rel and cid:
                                self._file_to_cards.setdefault(rel, []).append(str(cid))
                        except Exception:
                            continue
            files_json = manifest_dir / 'files.json'
            if files_json.exists():
                with open(files_json) as f:
                    files_list = json.load(f)
                if isinstance(files_list, list):
                    for fi in files_list:
                        rel = fi.get('relpath')
                        cids = fi.get('card_ids', []) or []
                        if rel and cids:
                            self._file_to_cards[rel] = [str(x) for x in cids]
                            for x in cids:
                                self.coverage.known_card_ids.add(str(x)) # Add to known_card_ids from manifest as well
        except Exception:
            pass
        
        # Ensure visited_cards_per_node is initialized for all known nodes
        for node_id in self.coverage.node_card_mapping.keys():
            self.coverage.visited_cards_per_node[node_id] = set()

        self.coverage.total_nodes = total_nodes
        # Update total_cards based on unique card paths collected from nodes (more accurate for per-node tracking)
        self.coverage.total_cards = len(self.coverage.known_card_ids) # Use the combined known_card_ids
        self._save()
        self.coverage.total_nodes = total_nodes
        self.coverage.total_cards = total_cards
        self._save()
    
    def track_node_visit(self, node_id: str):
        """Track that a node was visited during investigation."""
        with self.lock:
            self.coverage.add_node(node_id)
            self._save()
    
    def track_card_visit(self, card_path: str):
        """Track that a code card was analyzed."""
        with self.lock:
            # First, add to global visited_cards using the provided card_path directly
            self.coverage.add_card(card_path) # Assuming card_path is unique identifier for the card

            # Now, update visited_cards_per_node
            # Iterate through node_card_mapping to find which nodes contain this card_path
            for node_id, card_paths_in_node in self.coverage.node_card_mapping.items():
                if card_path in card_paths_in_node:
                    self.coverage.visited_cards_per_node.setdefault(node_id, set()).add(card_path)
            
            self._save()
    
    def track_nodes_batch(self, node_ids: list[str]):
        """Track multiple nodes visited at once."""
        with self.lock:
            for node_id in node_ids:
                self.coverage.add_node(node_id)
            self._save()
    
    def track_cards_batch(self, card_paths: list[str]):
        """Track multiple cards analyzed at once."""
        with self.lock:
            for card_path in card_paths:
                self.coverage.add_card(card_path)
            self._save()
    
    def add_investigation(self, investigation: dict[str, Any]):
        """Add an investigation to the session history."""
        with self.lock:
            self.session_data['investigations'].append({
                'timestamp': datetime.now().isoformat(),
                **investigation
            })
            self._save()
    
    def add_planning(self, plan_items: list[dict[str, Any]]):
        """Add a planning batch to the history."""
        with self.lock:
            self.session_data['planning_history'].append({
                'timestamp': datetime.now().isoformat(),
                'items': plan_items
            })
            self._save()
    
    def update_token_usage(self, tokens: dict[str, Any]):
        """Update token usage statistics."""
        with self.lock:
            # The token tracker passes a complex structure with total_usage, by_model, and history
            # We'll store the entire structure
            self.session_data['token_usage'] = tokens
            self._save()
    
    def get_coverage_stats(self) -> dict[str, Any]:
        """Get current coverage statistics."""
        return self.coverage.get_stats()
    
    def finalize(self, status: str = 'completed'):
        """Mark session as finalized."""
        with self.lock:
            self.session_data['status'] = status
            self.session_data['end_time'] = datetime.now().isoformat()
            self.session_data['coverage'] = self.coverage.get_stats()
            self._save()
    
    def set_status(self, status: str):
        """Set current session status without finalizing."""
        with self.lock:
            self.session_data['status'] = status
            # Do not touch end_time here; only set on finalize
            self._save()
    
    def _save(self):
        """Save session data to file (call within lock)."""
        try:
            # Include current coverage in saved data
            self.session_data['coverage'] = self.coverage.get_stats()
            
            with open(self.session_file, 'w') as f:
                json.dump(self.session_data, f, indent=2, default=str)
        except Exception as e:
            print(f"Warning: Failed to save session data: {e}")
