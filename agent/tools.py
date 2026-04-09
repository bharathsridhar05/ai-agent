# agent/tools.py

import subprocess  # Used to run shell commands
from pathlib import Path
import glob
import re


def read_file(path: str) -> str:
    """Read file contents."""
    try:
        with open(path, "r") as f:
            return f.read()
    except FileNotFoundError:
        return f"Error: File '{path}' not found."
    except Exception as e:
        return f"Error reading file: {str(e)}"


def write_file(path: str, content: str) -> str:
    """Create or overwrite file."""
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w") as f:
            f.write(content)

        return f"File '{path}' written successfully."
    except Exception as e:
        return f"Error writing file: {str(e)}"


def edit_file(path: str, find: str, replace: str) -> str:
    """Replace text in file safely."""
    try:
        with open(path, "r") as f:
            content = f.read()

        if find not in content:
            return f"Error: Text not found in '{path}'."

        new_content = content.replace(find, replace)

        with open(path, "w") as f:
            f.write(new_content)

        return f"File '{path}' updated successfully."

    except FileNotFoundError:
        return f"Error: File '{path}' not found."
    except Exception as e:
        return f"Error editing file: {str(e)}"


def glob_tool(pattern: str) -> str:
    """Find files matching pattern."""
    try:
        matches = glob.glob(pattern, recursive=True)
        return "\n".join(matches) if matches else "No files found."
    except Exception as e:
        return f"Error in glob: {str(e)}"


def grep_tool(pattern: str, path: str = ".") -> str:
    """Search inside files."""
    results = []

    for file_path in Path(path).rglob("*"):
        if not file_path.is_file():
            continue

        try:
            with open(file_path, "r", errors="ignore") as f:
                for i, line in enumerate(f, 1):
                    if re.search(pattern, line):
                        results.append(f"{file_path}:{i}:{line.strip()}")
        except:
            continue

    return "\n".join(results[:100]) if results else "No matches found."


def bash_tool(command: str) -> str:
    """
    Executes a shell command safely.

    Returns:
    - stdout
    - stderr
    - exit code
    """

    try:
        result = subprocess.run(
            command,
            shell=True,           # run in shell
            capture_output=True,  # capture stdout/stderr
            text=True             # return strings instead of bytes
        )

        # Format output cleanly
        return (
            f"Exit Code: {result.returncode}\n"
            f"STDOUT:\n{result.stdout}\n"
            f"STDERR:\n{result.stderr}"
        )

    except Exception as e:
        return f"Error executing command: {str(e)}"