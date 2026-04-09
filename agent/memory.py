# agent/memory.py

import json
from pathlib import Path
import uuid


# Directory to store memory files
MEMORY_DIR = Path("memory")
MEMORY_DIR.mkdir(exist_ok=True)

INDEX_FILE = MEMORY_DIR / "index.json"


def load_index():
    """Load memory index (list of stored memories)."""
    if INDEX_FILE.exists():
        return json.loads(INDEX_FILE.read_text())
    return []


def save_index(index):
    """Save memory index."""
    INDEX_FILE.write_text(json.dumps(index, indent=2))


def add_memory(content: str):
    """
    Store a new memory as a file.
    """

    memory_id = str(uuid.uuid4())

    memory_file = MEMORY_DIR / f"{memory_id}.json"

    data = {
        "id": memory_id,
        "content": content
    }

    # Save memory file
    memory_file.write_text(json.dumps(data, indent=2))

    # Update index
    index = load_index()
    index.append(data)
    save_index(index)

    return f"Memory saved: {content}"


def list_memories():
    """Return all stored memories."""
    index = load_index()

    if not index:
        return "No memories stored."

    return "\n".join([f"- {m['content']}" for m in index])


def delete_memory(keyword: str):
    """
    Delete memory containing keyword.
    """

    index = load_index()
    new_index = []

    deleted = False

    for mem in index:
        if keyword.lower() in mem["content"].lower():
            # Delete file
            file_path = MEMORY_DIR / f"{mem['id']}.json"
            if file_path.exists():
                file_path.unlink()
            deleted = True
        else:
            new_index.append(mem)

    save_index(new_index)

    return "Memory deleted." if deleted else "No matching memory found."


def get_memory_context():
    """
    Load all memory content for system prompt.
    """
    index = load_index()

    if not index:
        return ""

    combined = "\n".join([m["content"] for m in index])

    return f"Known facts:\n{combined}"