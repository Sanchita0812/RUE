import os
import datetime
from sqlalchemy.orm import Session
from rue.understanding.structural.local_builder import LocalGraphBuilder
from rue.understanding.store.models import Repository, GraphNode, GraphEdge
from rue.understanding.semantic.embedding import generate_embeddings_batch

class RepositoryIndexer:
    """
    Orchestrates the offline phase:
    1. Clone/Fetch repo
    2. Build Structural Graph
    3. Generate embeddings
    4. Store in Postgres
    """
    
    def __init__(self, db: Session):
        self.db = db
        
    def index_repository(self, repo_url: str, repo_path: str, name: str, language: str) -> Repository:
        # Check if exists
        repo = self.db.query(Repository).filter(Repository.url == repo_url).first()
        if not repo:
            repo = Repository(name=name, url=repo_url, language=language)
            self.db.add(repo)
            self.db.commit()
            self.db.refresh(repo)
            
        # 1. Build Local Semantic Graph using Tree-sitter
        adapter = LocalGraphBuilder(repo_path, name)
        adapter.build_graph()
        
        # 2. Extract nodes and edges
        raw_nodes = adapter.get_nodes()
        raw_edges = adapter.get_edges()
        
        if not raw_nodes:
            print("No nodes returned from the local parser.")
            return repo
            
        # 3. Generate embeddings in batch for efficiency
        # Assuming node dict has 'name' or 'docstring' to embed
        texts_to_embed = []
        for node in raw_nodes:
            # We embed the name and docstring if available to support semantic search
            text = f"{node.get('type', '')} {node.get('name', '')} {node.get('docstring', '')}"
            texts_to_embed.append(text)
            
        embeddings = generate_embeddings_batch(texts_to_embed)
        
        # 4. Save to Database
        # Clean old nodes/edges for this repo (naive re-indexing)
        self.db.query(GraphEdge).filter(GraphEdge.source.has(repo_id=repo.id)).delete(synchronize_session=False)
        self.db.query(GraphNode).filter(GraphNode.repo_id == repo.id).delete()
        
        db_nodes = []
        node_id_map = {} # map structural id to our DB id
        
        for idx, n in enumerate(raw_nodes):
            gn = GraphNode(
                repo_id=repo.id,
                entity_type=n.get('type', 'unknown'),
                name=n.get('name', ''),
                file_path=n.get('file', ''),
                line_start=n.get('start_line', 0),
                line_end=n.get('end_line', 0),
                docstring=n.get('docstring', ''),
                metadata_json=n,
                embedding=embeddings[idx]
            )
            self.db.add(gn)
            db_nodes.append(gn)
            
        self.db.commit()
        
        # Build node id map based on name + filepath
        for gn in db_nodes:
            key = f"{gn.file_path}:{gn.name}"
            node_id_map[key] = gn.id
            
        # Insert edges
        for e in raw_edges:
            source_key = e.get("source")
            target_key = e.get("target")
            
            if source_key in node_id_map and target_key in node_id_map:
                ge = GraphEdge(
                    source_id=node_id_map[source_key],
                    target_id=node_id_map[target_key],
                    edge_type=e.get('type', 'calls'),
                    metadata_json=e
                )
                self.db.add(ge)
                
        repo.indexed_at = datetime.datetime.utcnow()
        repo.index_version = (repo.index_version or 0) + 1
        self.db.commit()
        
        print("✅ Indexing completely finished!")
        
        return repo
