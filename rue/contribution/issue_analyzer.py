from sqlalchemy.orm import Session
from rue.understanding.semantic import gemini_client
from rue.understanding.store.models import Repository, Issue

class IssueAnalyzer:
    def __init__(self, db: Session):
        self.db = db
        
    def analyze(self, issue_url: str, issue_text: str, repo: Repository) -> Issue:
        analysis = gemini_client.extract_intent_and_entities(issue_text)
        
        intent = analysis.get("intent", "UNKNOWN")
        entities = []
        for v in analysis.get("entities", {}).values():
            if isinstance(v, list):
                entities.extend(v)
                
        issue = Issue(
            repo_id=repo.id,
            issue_url=issue_url,
            issue_text=issue_text,
            intent_label=intent,
            entities=entities
        )
        self.db.add(issue)
        self.db.commit()
        self.db.refresh(issue)
        return issue
