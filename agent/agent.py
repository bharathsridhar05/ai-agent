# agent/agent.py

import anthropic
import os
from dotenv import load_dotenv

# -----------------------------
# 🔧 IMPORT TOOLS (execution layer)
# -----------------------------
from tools import (
    read_file,
    write_file,
    edit_file,
    glob_tool,
    grep_tool,
    bash_tool
)

# -----------------------------
# 🧠 IMPORT CONFIG + CONTEXT
# -----------------------------
from config import load_config
from context import load_project_context

# -----------------------------
# 🧠 IMPORT MEMORY + SESSION
# -----------------------------
from memory import (
    add_memory,
    list_memories,
    delete_memory,
    get_memory_context
)

from session import save_session


# -----------------------------
# 🔑 SETUP
# -----------------------------
load_dotenv()

client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

# Load config (global → project → local)
CONFIG = load_config()

MODEL = CONFIG.get("model", "claude-haiku-4-5-20251001")

# -----------------------------
# 🧠 PLAN MODE STATE
# -----------------------------
PLAN_MODE = False        # Whether agent is in planning mode
CURRENT_PLAN = None      # Stores generated plan


# -----------------------------
# 🛡️ PERMISSIONS
# -----------------------------
DEFAULT_PERMISSIONS = {
    "read_file": "allow",
    "glob": "allow",
    "grep": "allow",
    "write_file": "prompt",
    "edit_file": "prompt",
    "bash": "prompt"
}

# Merge config override
PERMISSIONS = {**DEFAULT_PERMISSIONS, **CONFIG.get("permissions", {})}


# -----------------------------
# 🧠 TOOL DEFINITIONS (LLM side)
# -----------------------------
TOOLS = [
    {
        "name": "read_file",
        "description": "Read file contents",
        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}
    },
    {
        "name": "write_file",
        "description": "Write full file",
        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "content": {"type": "string"}}, "required": ["path", "content"]}
    },
    {
        "name": "edit_file",
        "description": "Replace text in file",
        "input_schema": {"type": "object", "properties": {"path": {"type": "string"}, "find": {"type": "string"}, "replace": {"type": "string"}}, "required": ["path", "find", "replace"]}
    },
    {
        "name": "glob",
        "description": "Find files",
        "input_schema": {"type": "object", "properties": {"pattern": {"type": "string"}}, "required": ["pattern"]}
    },
    {
        "name": "grep",
        "description": "Search code",
        "input_schema": {"type": "object", "properties": {"pattern": {"type": "string"}, "path": {"type": "string"}}, "required": ["pattern"]}
    },
    {
        "name": "bash",
        "description": "Run shell command",
        "input_schema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}
    },
    {
    "name": "spawn_subagent",
    "description": "Run a subtask in a separate agent",
    "input_schema": {
        "type": "object",
        "properties": {
            "task": {"type": "string"}
            },
        "required": ["task"]
        }
    }   
]


# -----------------------------
# 🧠 SYSTEM PROMPT
# -----------------------------
def build_system_prompt():
    """
    Combine:
    - base prompt
    - AGENTS.md
    - persistent memory
    """

    base = (
        "You are an AI coding agent.\n"
        "You can read, write, edit files, search code, and run shell commands.\n"
        "Be safe and precise.\n"
    )

    project_context = load_project_context()
    memory_context = get_memory_context()

    prompt = base

    if project_context:
        prompt += "\n\nProject Context:\n" + project_context

    if memory_context:
        prompt += "\n\nMemory:\n" + memory_context

    return prompt

# -----------------------------
# 🧠 PLAN MODE PROMPT
# -----------------------------
def build_plan_prompt():
    """
    Used ONLY in plan mode.

    Forces agent to THINK, not ACT.
    """

    return (
        "You are a senior software architect.\n"
        "Analyze the task and create a step-by-step plan.\n"
        "DO NOT modify any files.\n"
        "DO NOT call write/edit tools.\n"
        "Only describe what should be done.\n"
    )


# -----------------------------
# 🧠 CONTEXT MANAGEMENT
# -----------------------------
MAX_TOKENS = 200000
THRESHOLD = int(MAX_TOKENS * 0.8)


def estimate_tokens(messages):
    """Rough token estimation."""
    return sum(len(str(m["content"])) for m in messages) // 4


def summarize_messages(messages):
    """Summarize older conversation."""
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=300,
            messages=[{"role": "user", "content": f"Summarize:\n{messages}"}]
        )

        return "".join([b.text for b in response.content if b.type == "text"])

    except Exception as e:
        return f"Summary failed: {e}"


def manage_context(messages):
    """Compress conversation if too large."""
    if estimate_tokens(messages) < THRESHOLD:
        return messages

    mid = len(messages) // 2
    summary = summarize_messages(messages[:mid])

    return [{"role": "system", "content": f"Summary:\n{summary}"}] + messages[mid:]


# -----------------------------
# 🔧 TOOL EXECUTION
# -----------------------------
def execute_tool(name, args):
    if name == "read_file":
        return read_file(**args)
    if name == "write_file":
        return write_file(**args)
    if name == "edit_file":
        return edit_file(**args)
    if name == "glob":
        return glob_tool(**args)
    if name == "grep":
        return grep_tool(**args)
    if name == "bash":
        return bash_tool(**args)
    elif name == "spawn_subagent":
        return run_subagent(**args)
    return "Unknown tool"


# -----------------------------
# 🔐 PERMISSION HANDLER
# -----------------------------
def confirm_tool_execution(name, args):
    print(f"\n⚠️ Tool: {name}")
    print(f"Args: {args}")
    return input("Allow? (y/n): ").lower() == "y"

def run_subagent(task: str) -> str:
    """
    Runs a subagent with isolated context.

    Key idea:
    - Fresh conversation (no clutter)
    - Same tools available
    - Returns final result only
    """

    print(f"\n🤖 Subagent started for task: {task}\n")

    sub_messages = [
        {
            "role": "system",
            "content": (
                "You are a subagent.\n"
                "Solve the given task independently.\n"
                "Use tools if needed.\n"
                "Return a clear final answer."
            )
        },
        {
            "role": "user",
            "content": task
        }
    ]

    while True:
        response = client.messages.create(
            model=MODEL,
            max_tokens=800,
            tools=TOOLS,
            messages=sub_messages
        )

        sub_messages.append({
            "role": "assistant",
            "content": response.content
        })

        tool_used = False

        for block in response.content:

            if block.type == "tool_use":
                tool_used = True

                name = block.name
                args = block.input

                # Execute tool directly (no permission prompt for subagents)
                result = execute_tool(name, args)

                sub_messages.append({
                    "role": "user",
                    "content": [{
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    }]
                })

        if not tool_used:
            final = "".join(
                b.text for b in response.content if b.type == "text"
            )

            print(f"\n🤖 Subagent finished\n")
            return final

# -----------------------------
# 🤖 MAIN AGENT LOOP
# -----------------------------
def run_agent(messages):
    """
    Main agent loop with:
    - plan mode
    - tool calling
    - permissions
    - memory
    """

    global PLAN_MODE
    global CURRENT_PLAN

    # -------------------------
    # 🧠 HANDLE PLAN COMMANDS
    # -------------------------
    last = messages[-1]["content"]

    if isinstance(last, str):

        # ENTER PLAN MODE
        if last.lower().startswith("plan"):
            PLAN_MODE = True

            # Extract actual task
            task = last.replace("plan", "", 1).strip()

            # Replace user message with task
            messages[-1]["content"] = task

            print("\n🧠 PLAN MODE ENABLED\n")

        # EXECUTE PLAN
        elif last.lower() == "execute plan":
            PLAN_MODE = False

            if CURRENT_PLAN:
                messages.append({
                    "role": "user",
                    "content": f"Execute this plan:\n{CURRENT_PLAN}"
                })

            print("\n🚀 EXECUTING PLAN\n")

        # EXIT PLAN
        elif last.lower() == "exit plan":
            PLAN_MODE = False
            print("\n❌ PLAN MODE EXITED\n")
            return

    # -------------------------
    # 🧠 SYSTEM PROMPT INJECTION
    # -------------------------
    if not any(m["role"] == "system" for m in messages):

        if PLAN_MODE:
            messages.insert(0, {
                "role": "system",
                "content": build_plan_prompt()
            })
        else:
            messages.insert(0, {
                "role": "system",
                "content": build_system_prompt()
            })

    while True:
        try:
            # -------------------------
            # 🧠 CONTEXT MANAGEMENT
            # -------------------------
            messages = manage_context(messages)

            # -------------------------
            # 🤖 CALL LLM
            # -------------------------
            response = client.messages.create(
                model=MODEL,
                max_tokens=800,
                tools=TOOLS,
                messages=messages
            )

            # Save assistant response
            messages.append({
                "role": "assistant",
                "content": response.content
            })

            tool_used = False

            # -------------------------
            # 🔧 TOOL EXECUTION LOOP
            # -------------------------
            for block in response.content:

                if block.type == "tool_use":
                    tool_used = True

                    name = block.name
                    args = block.input

                    # In PLAN MODE → block write/edit tools
                    if PLAN_MODE and name in ["write_file", "edit_file", "bash"]:
                        result = "Plan mode: tool execution blocked."
                    else:
                        mode = PERMISSIONS.get(name, "deny")

                        if mode == "deny":
                            result = f"Permission denied for {name}"

                        elif mode == "prompt":
                            if not confirm_tool_execution(name, args):
                                result = f"User denied {name}"
                            else:
                                result = execute_tool(name, args)

                        else:
                            result = execute_tool(name, args)

                    print(f"\n🔧 {name} → {args}")
                    print(f"📄 Result: {result[:200]}...\n")

                    # Send tool result back to LLM
                    messages.append({
                        "role": "user",
                        "content": [{
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result
                        }]
                    })

            # -------------------------
            # ✅ FINAL RESPONSE
            # -------------------------
            if not tool_used:

                final = "".join(
                    b.text for b in response.content if b.type == "text"
                )

                print("\n🤖 Claude:", final)

                # If in PLAN MODE → store plan instead of executing
                if PLAN_MODE:
                    CURRENT_PLAN = final
                    print("\n📋 Plan saved. Type 'execute plan' to run.\n")

                else:
                    session_id = save_session(messages)
                    print(f"\n💾 Session saved: {session_id}")

                return

        except Exception as e:
            print(f"\n❌ Error: {e}")
            return