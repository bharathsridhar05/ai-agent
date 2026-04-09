# agent/context.py

from pathlib import Path


def load_project_context():
    """
    Loads AGENTS.md if present.

    This gives project-specific instructions to the agent.
    """

    path = Path("AGENTS.md")

    if not path.exists():
        # No file → return empty (important: no crash)
        return ""

    try:
        with open(path, "r") as f:
            return f.read()
    except Exception as e:
        return f"Error reading AGENTS.md: {str(e)}"