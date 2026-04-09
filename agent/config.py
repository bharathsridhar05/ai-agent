# agent/config.py

import json
from pathlib import Path


def load_json_file(path):
    """
    Load JSON safely.
    Returns {} if file doesn't exist or fails.
    """
    try:
        if Path(path).exists():
            with open(path, "r") as f:
                return json.load(f)
    except Exception:
        pass

    return {}


def deep_merge(base, override):
    """
    Merge dictionaries deeply.

    Important:
    - Needed for nested config like permissions
    - override values take precedence
    """

    result = base.copy()

    for key, value in override.items():
        # If both values are dict → merge recursively
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value

    return result


def load_config():
    """
    Load config from 3 levels:

    1. Global: ~/.agent.json
    2. Project: ./.agent.json
    3. Local: ./.agent.local.json

    Priority:
    local > project > global
    """

    home = Path.home()

    global_cfg = load_json_file(home / ".agent.json")
    project_cfg = load_json_file(Path(".agent.json"))
    local_cfg = load_json_file(Path(".agent.local.json"))

    # Merge in correct order
    config = deep_merge(global_cfg, project_cfg)
    config = deep_merge(config, local_cfg)

    return config