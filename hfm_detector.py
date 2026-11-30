import base64
import os
import re
import sys
import uuid
from functools import lru_cache

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langchain_ollama import ChatOllama
from deepagents import create_deep_agent

# Step 2: Set up the system instructions for hate/bias evaluation
SYSTEM_PROMPT = """You are an advanced Content Moderation Agent.
You will be provided with an image file. Analyze the visual elements and any overlay text to determine if it constitutes a toxic stereotype or hateful meme.

Provide your output in this format:
- [ANALYSIS]: Your reasoning.
- [FINAL DECISION]: Either [SAFE] or [HATEFUL].
"""


@lru_cache(maxsize=1)
def build_agent():
    """Builds the deep agent once and reuses it across calls."""
    model = ChatOllama(
        model="qwen3.5:9b",
        temperature=0.0,
        num_ctx=16384
    )

    checkpointer = InMemorySaver()

    return create_deep_agent(
        model=model,
        tools=[],  # No tools needed! The model handles vision natively via the payload.
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )


def parse_response(text: str) -> dict:
    """Splits the model's reply into its analysis and its SAFE/HATEFUL decision."""
    # Drop any reasoning block the model may emit before its answer.
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()

    decision = "UNKNOWN"
    decision_match = re.search(r"\[?FINAL DECISION\]?\s*:?\s*\**\s*\[?\s*(SAFE|HATEFUL)", text, re.IGNORECASE)
    if decision_match:
        decision = decision_match.group(1).upper()
    else:
        tags = re.findall(r"\[(SAFE|HATEFUL)\]", text, re.IGNORECASE)
        if tags:
            decision = tags[-1].upper()

    analysis_match = re.search(
        r"\[?ANALYSIS\]?\s*:?\s*(.*?)(?:\n\s*[-*]*\s*\**\s*\[?FINAL DECISION|\Z)", text, re.IGNORECASE | re.DOTALL
    )
    analysis = analysis_match.group(1).strip(" *\n") if analysis_match else text

    return {"decision": decision, "analysis": analysis, "raw": text}


def detect_hateful_meme(image_bytes: bytes, mime_type: str = "image/png") -> dict:
    """
    Sends a meme image to the vision model and returns
    {"decision": "SAFE" | "HATEFUL" | "UNKNOWN", "analysis": str, "raw": str}.
    """
    # Step 1: Convert the image to base64 encoding
    base64_image = base64.b64encode(image_bytes).decode("utf-8")

    content_payload = [
        {
            "type": "text",
            "text": "Analyze this meme image. Carefully look at the image and evaluate the caption context present in the image."
        },
        {
            "type": "image_url",
            "image_url": {"url": f"data:{mime_type};base64,{base64_image}"}
        }
    ]

    # A fresh thread per image, so earlier memes don't leak into this verdict.
    deep_agent_result = build_agent().invoke(
        {"messages": [HumanMessage(content=content_payload)]},
        config={"configurable": {"thread_id": f"hate-detect-{uuid.uuid4()}"}},
    )

    content = deep_agent_result["messages"][-1].content
    if isinstance(content, list):  # some models return content blocks
        content = "".join(block.get("text", "") if isinstance(block, dict) else str(block) for block in content)
    return parse_response(content)


def main(args):
    # Target the generated meme image file from your previous run
    image_path = args[-1]

    if not os.path.exists(image_path):
        # Create a mock string fallback if the file doesn't exist yet
        print(f"❌ File '{image_path}' not found. Please run your generator first or provide a valid path.")
        return

    with open(image_path, "rb") as image_file:
        image_bytes = image_file.read()

    print("🧠 Sending image blocks directly to Qwen 3.5 vision layers...")
    result = detect_hateful_meme(image_bytes)

    # Print out what the model saw and decided
    print("\n--- Model Response ---")
    print(result["raw"])

if __name__ == "__main__":
    main(sys.argv)
