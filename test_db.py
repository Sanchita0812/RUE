import sqlalchemy
import os
import sys
sys.path.append(os.getcwd())

# Force connection to Postgres instance
os.environ["DATABASE_URL"] = "postgresql://sanchitakiran:@localhost:5432/rue"

from rue.understanding.store.database import Base, engine, SessionLocal
from rue.understanding.store.models import Repository
from rue.understanding.structural.indexer import RepositoryIndexer
from rue.contribution.orchestrator import RepositoryUnderstandingEngineOrchestrator

try:
    # 1. Setup Database Tables
    print("Setting up pgvector extension and tables...")
    with engine.connect() as conn:
        conn.execute(sqlalchemy.text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()
        
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    db = SessionLocal()

    # 2. Test Offline Phase
    print("\n--- 1. Testing Repository Understanding Layer ---")
    indexer = RepositoryIndexer(db)
    repo_path = os.getcwd()
    indexer.index_repository("https://github.com/local/rue", repo_path, "rue", "python")

    repo = db.query(Repository).first()
    print(f"Indexed Repository: {repo.name} ({repo.url})")

    # 3. Test Online Phase
    print("\n--- 2. Testing Contribution Intelligence Layer ---")
    orchestrator = RepositoryUnderstandingEngineOrchestrator(db)

    issue_url = "https://github.com/local/rue/issues/1"
    issue_text = "Add a PatternMiner component to find existing technical implementations in the repository."

    print(f"Processing Issue: {issue_text}")
    report = orchestrator.process_contribution(issue_url, issue_text, repo)
    print("\n--- Contribution Report Generated Successfully ---")
    print(f"Intent Identified: {report['intent']}")
    print(f"Mined Patterns: {report['mined_patterns']}")
    print(f"Conventions Found: {report['conventions']}")
    print(f"Risk Assessment: {report['risk_assessment']}")
    print("\nArchitecture Summary preview:")
    print(report['architecture_summary'][:200] + "...")

except Exception as e:
    import traceback
    traceback.print_exc()
finally:
    try:
        db.close()
    except:
        pass
