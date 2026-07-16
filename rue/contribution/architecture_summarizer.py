from typing import List
from rue.understanding.semantic import gemini_client
from rue.understanding.store.models import GraphNode

class ArchitectureSummarizer:
    def summarize(self, context_snippets: str, nodes: List[GraphNode]) -> str:
        """
        Generates subsystem overview, execution flow, relevant abstractions, architectural boundaries, and dependencies.
        """
        graph_desc = f"Identified {len(nodes)} core components within architectural boundaries."
        return gemini_client.generate_architecture_summary(context_snippets, graph_desc)
