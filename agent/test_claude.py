import anthropic
import os
from dotenv import load_dotenv

load_dotenv()

client = anthropic.Anthropic(
    api_key=os.getenv("ANTHROPIC_API_KEY")
)

response = client.messages.create(
    model="claude-haiku-4-5-20251001",
    max_tokens=50,
    messages=[
        {"role": "user", "content": "Hello!"}
    ]
)

print(response.content)

tools = [
    {
        "name": "read_file",
        "description": "Read a file from disk",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"}
            },
            "required": ["path"]
        }
    }
]

response = client.messages.create(
    model="claude-haiku-4-5-20251001",
    max_tokens=200,
    tools=tools,
    messages=[
        {"role": "user", "content": "Read main.py"}
    ]
)

for block in response.content:
    if block.type == "tool_use":
        print("Tool:", block.name)
        print("Input:", block.input)