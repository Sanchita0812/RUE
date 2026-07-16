from typing import List
from rue.understanding.store.models import GraphNode

class ContextBuilder:
    def build(self, nodes: List[GraphNode]) -> str:
        """
        Merges structural context, semantic context, repository metadata, tests, and examples
        to produce a Repository Context Package.
        """
        context = "--- REPOSITORY CONTEXT PACKAGE ---\n\n"
        for n in nodes:
            context += f"Component: {n.entity_type} {n.name} (File: {n.file_path})\n"
            if n.docstring:
                context += f"Documentation:\n{n.docstring}\n"
            context += "-" * 40 + "\n"
        return context
