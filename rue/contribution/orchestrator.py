from sqlalchemy.orm import Session
from rue.understanding.store.models import Repository
from rue.contribution.issue_analyzer import IssueAnalyzer
from rue.contribution.query_planner import QueryPlanner
from rue.contribution.context_builder import ContextBuilder
from rue.contribution.architecture_summarizer import ArchitectureSummarizer
from rue.contribution.contribution_planner import ContributionPlanner
from rue.contribution.risk_analyzer import RiskAnalyzer
from rue.contribution.pattern_miner import PatternMiner
from rue.contribution.convention_extractor import ConventionExtractor

class RepositoryUnderstandingEngineOrchestrator:
    def __init__(self, db: Session):
        self.db = db
        self.issue_analyzer = IssueAnalyzer(db)
        self.query_planner = QueryPlanner(db)
        self.context_builder = ContextBuilder()
        self.architecture_summarizer = ArchitectureSummarizer()
        self.contribution_planner = ContributionPlanner()
        self.risk_analyzer = RiskAnalyzer()
        self.pattern_miner = PatternMiner()
        self.convention_extractor = ConventionExtractor()

    def process_contribution(self, issue_url: str, issue_text: str, repo: Repository) -> dict:
        """
        Orchestrates the Contribution Intelligence Layer.
        Given an issue, it determines affected subsystems, architecture, modules, and existing implementation patterns,
        outputting a deep repository understanding report.
        """
        # 1. Analyze Issue
        issue = self.issue_analyzer.analyze(issue_url, issue_text, repo)
        
        # 2. Extract Repository Conventions
        conventions = self.convention_extractor.extract_conventions(repo.id)
        
        # 3. Mine Existing Patterns
        patterns = self.pattern_miner.mine_patterns(issue.intent_label, repo.id)
        
        # 4. Plan Queries & Identify Repository Concepts
        nodes = self.query_planner.execute_queries(issue)
        
        # 5. Build Context Package
        context_package = self.context_builder.build(nodes)
        
        # 6. Summarize Architecture
        arch_summary = self.architecture_summarizer.summarize(context_package, nodes)
        
        # 7. Generate Contribution Roadmap
        roadmap = self.contribution_planner.plan(issue.issue_text, arch_summary, context_package)
        
        # 8. Analyze Risk
        risk_report = self.risk_analyzer.estimate_impact(roadmap)
        
        return {
            "issue_id": issue.id,
            "intent": issue.intent_label,
            "conventions": conventions,
            "mined_patterns": patterns,
            "architecture_summary": arch_summary,
            "contribution_roadmap": roadmap,
            "risk_assessment": risk_report
        }
