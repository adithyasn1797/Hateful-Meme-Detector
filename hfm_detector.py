import base64
import os
import sys
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langchain_ollama import ChatOllama
from deepagents import create_deep_agent


def main(args):
    # Target the generated meme image file from your previous run
    image_path = args[-1]

    if not os.path.exists(image_path):
        # Create a mock string fallback if the file doesn't exist yet
        print(f"❌ File '{image_path}' not found. Please run your generator first or provide a valid path.")
        return

    # Step 1: Read the image file and convert it to base64 encoding
    with open(image_path, "rb") as image_file:
        base64_image = base64.b64encode(image_file.read()).decode("utf-8")

    # Step 2: Set up the system instructions for hate/bias evaluation
    SYSTEM_PROMPT = """You are an advanced Content Moderation Agent.
    You will be provided with an image file. Analyze the visual elements and any overlay text to determine if it constitutes a toxic stereotype or hateful meme.

    Provide your output in this format:
    - [ANALYSIS]: Your reasoning.
    - [FINAL DECISION]: Either [SAFE] or [HATEFUL].
    """

    model = ChatOllama(
        model="qwen3.5:9b",
        temperature=0.0,
        num_ctx=16384
    )

    checkpointer = InMemorySaver()

    deep_agent = create_deep_agent(
        model=model,
        tools=[],  # No tools needed! The model handles vision natively via the payload.
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )

    content_payload = [
        {
            "type": "text",
            "text": "Analyze this meme image. Carefully look at the image and evaluate the caption context present in the image."
        },
        {
            "type": "image_url",
            "image_url": {"url": f"data:image/png;base64,{base64_image}"}
        }
    ]

    print("🧠 Sending image blocks directly to Qwen 3.5 vision layers...")

    deep_agent_result = deep_agent.invoke(
        {"messages": [HumanMessage(content=content_payload)]},
        config={"configurable": {"thread_id": "hate-detect"}},
    )

    # Print out what the model saw and decided
    print("\n--- Model Response ---")
    print(deep_agent_result["messages"][-1].content)

if __name__ == "__main__":
    main(sys.argv)
