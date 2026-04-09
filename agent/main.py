# agent/main.py

# Import agent function
from agent import run_agent


def run_repl():
    """
    CLI loop:
    - Takes user input
    - Sends to agent
    - Maintains conversation history
    """

    print("🤖 AI Agent (type 'exit' or 'quit' to stop)\n")

    # Conversation memory (shared across turns)
    messages = []

    while True:
        try:
            # Read user input
            user_input = input("🧑 You: ")

            # Exit condition
            if user_input.lower() in ["exit", "quit"]:
                print("👋 Exiting...")
                break

            # Add user message to history
            messages.append({
                "role": "user",
                "content": user_input
            })

            # Run agent (this may call tools internally)
            run_agent(messages)

        except KeyboardInterrupt:
            # Handle Ctrl+C gracefully
            print("\n👋 Interrupted. Exiting...")
            break


# Entry point
if __name__ == "__main__":
    run_repl()