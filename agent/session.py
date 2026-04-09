# agent/session.py

import json
from pathlib import Path
import uuid

SESSION_DIR = Path("sessions")
SESSION_DIR.mkdir(exist_ok=True)


def save_session(messages):
    """
    Save full conversation.
    """

    session_id = str(uuid.uuid4())

    file = SESSION_DIR / f"{session_id}.json"

    file.write_text(json.dumps(messages, indent=2))

    return session_id


def load_session(session_id):
    """
    Load previous session.
    """

    file = SESSION_DIR / f"{session_id}.json"

    if not file.exists():
        return None

    return json.loads(file.read_text())