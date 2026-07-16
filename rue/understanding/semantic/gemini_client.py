from google import genai
from rue.understanding.store.config import settings
import json

client = genai.Client(api_key=settings.GEMINI_API_KEY)

# Use Gemini 2.5 Flash as standard for complex reasoning tasks (avoids free tier quota limits on Pro)
MODEL_NAME = 'gemini-2.5-flash'

def extract_intent_and_entities(issue_text: str) -> dict:
    prompt = f"""
    TASK: Extract intent and entities from a GitHub issue.
    ISSUE TEXT: {issue_text}
    INSTRUCTIONS:
    1. Classify the issue intent as one of: BUG, FEATURE, REFACTOR, DOCUMENTATION, DEPENDENCY
    2. Extract all mentioned entity types: FILES, FUNCTIONS, CLASSES, MODULES, CONSTANTS
    3. Identify the core problem or goal in 1-2 sentences
    4. List any constraints or requirements
    OUTPUT FORMAT (JSON ONLY, no markdown formatting blocks):
    {{
      "intent": "BUG|FEATURE|REFACTOR|...",
      "core_problem": "...",
      "entities": {{ "files": [], "functions": [], "classes": [], "modules": [] }},
      "constraints": []
    }}
    """
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )
    try:
        return json.loads(response.text.strip().replace('```json', '').replace('```', ''))
    except Exception as e:
        print(f"JSON parsing error: {e}")
        return {}

def generate_architecture_summary(context_snippets: str, graph_description: str) -> str:
    prompt = f"""
    TASK: Generate a developer-friendly architecture summary.
    CONTEXT: {context_snippets}
    SUBGRAPH NODES AND EDGES: {graph_description}
    INSTRUCTIONS:
    1. Describe the high-level subsystem responsibilities
    2. Explain key components and their relationships
    3. Identify critical dependencies
    4. Highlight architectural patterns used
    5. Note any known limitations or technical debt
    OUTPUT FORMAT: A markdown document with:
    - Overview (2-3 sentences)
    - Key Components (table)
    - Data Flow (narrative)
    - Critical Dependencies (list)
    - Common Patterns (list)
    """
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )
    return response.text

def generate_roadmap(issue: str, architecture_summary: str, context_snippets: str) -> str:
    prompt = f"""
    TASK: Generate an implementation roadmap for a GitHub issue.
    ISSUE: {issue}
    ARCHITECTURE SUMMARY: {architecture_summary}
    AVAILABLE CONTEXT: {context_snippets}
    INSTRUCTIONS:
    1. Break down the implementation into logical steps
    2. For each step, specify:
       - Files to modify/create
       - Key functions/classes involved
       - Subtasks and dependencies
       - Tests to add
    3. Identify potential pitfalls
    4. Estimate effort (1-5 hour scale)
    5. Suggest validation approach
    
    OUTPUT FORMAT:
    Numbered steps with:
    [Step N: Title]
    - Files: [list]
    - Key components: [list]
    - Subtasks: [list]
    - Tests: [list]
    - Effort: [estimate]
    - Risks: [list]
    """
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )
    return response.text
