from rue.understanding.semantic import gemini_client

class ContributionPlanner:
    def plan(self, issue_text: str, architecture_summary: str, context_snippets: str) -> str:
        """
        Generates an implementation roadmap, suggested reading order, relevant files, architectural dependencies,
        validation strategies, suggested tests, and files that should not be modified.
        """
        return gemini_client.generate_roadmap(issue_text, architecture_summary, context_snippets)
