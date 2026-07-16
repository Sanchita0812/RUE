from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List
from rue.understanding.semantic.embedding import generate_embedding
from rue.understanding.store.models import Issue, GraphNode

class QueryPlanner:
    def __init__(self, db: Session):
        self.db = db
        
    def execute_queries(self, issue: Issue) -> List[GraphNode]:
        """
        Uses hybrid retrieval (vector search, entity matching) to identify relevant repository concepts.
        Currently implements semantic vector search, but will be expanded to support AST graph traversal and metadata.
        """
        issue_embedding = generate_embedding(issue.issue_text)
        vector_str = "[" + ",".join(map(str, issue_embedding)) + "]"
        
        query = text("""
            SELECT id, name, file_path, docstring, embedding <=> :vector AS distance
            FROM graph_nodes
            WHERE repo_id = :repo_id
            ORDER BY distance ASC
            LIMIT 10
        """)
        
        result = self.db.execute(query, {"vector": vector_str, "repo_id": issue.repo_id})
        
        nodes = []
        for row in result:
            node = self.db.query(GraphNode).get(row.id)
            if node:
                nodes.append(node)
                
        return nodes
