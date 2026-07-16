from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.orm import Session
from rue.understanding.store.database import get_db
from rue.understanding.store.models import Repository, Issue, GraphNode, GraphEdge
from rue.understanding.structural.indexer import RepositoryIndexer
from rue.contribution.orchestrator import RepositoryUnderstandingEngineOrchestrator

router = APIRouter()

class IndexRequest(BaseModel):
    repo_url: str
    repo_path: str
    name: str
    language: str

class AnalyzeRequest(BaseModel):
    repo_url: str
    issue_url: str
    issue_text: str

def run_indexing_task(req: IndexRequest, db: Session):
    try:
        indexer = RepositoryIndexer(db)
        indexer.index_repository(req.repo_url, req.repo_path, req.name, req.language)
    except Exception as e:
        print(f"Indexing failed: {e}")

@router.post("/index")
def index_repo(req: IndexRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """
    Triggers the offline Repository Understanding Layer phase asynchronously.
    """
    background_tasks.add_task(run_indexing_task, req, db)
    return {"status": "Repository Understanding Indexing started in background."}

@router.post("/analyze")
def analyze_issue(req: AnalyzeRequest, db: Session = Depends(get_db)):
    """
    Triggers the online Contribution Intelligence Layer phase and generates a comprehensive understanding report.
    """
    repo = db.query(Repository).filter(Repository.url == req.repo_url).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found. Please index it first.")
        
    try:
        orchestrator = RepositoryUnderstandingEngineOrchestrator(db)
        report = orchestrator.process_contribution(req.issue_url, req.issue_text, repo)
        return report
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/repositories")
def list_repositories(db: Session = Depends(get_db)):
    """
    Returns a list of all indexed repositories in the Knowledge Store.
    """
    repos = db.query(Repository).all()
    return [{"id": repo.id, "name": repo.name, "url": repo.url} for repo in repos]

@router.get("/graph/{repo_id}")
def get_graph(repo_id: int, db: Session = Depends(get_db)):
    """
    Returns structural nodes and edges for a specific repository formatted for visualization.
    """
    repo = db.query(Repository).filter(Repository.id == repo_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found")
        
    nodes = db.query(GraphNode).filter(GraphNode.repo_id == repo_id).all()
    edges = db.query(GraphEdge).join(GraphNode, GraphEdge.source_id == GraphNode.id).filter(GraphNode.repo_id == repo_id).all()
    
    response_nodes = []
    for n in nodes:
        response_nodes.append({
            "id": str(n.id),
            "name": n.name,
            "type": n.entity_type,
            "file": n.file_path,
            "docstring": n.docstring
        })
        
    response_links = []
    for e in edges:
        response_links.append({
            "source": str(e.source_id),
            "target": str(e.target_id),
            "type": e.edge_type
        })
        
    return {"nodes": response_nodes, "links": response_links}
