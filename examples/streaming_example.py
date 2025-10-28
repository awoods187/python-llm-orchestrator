"""Streaming request example for LLM Orchestrator."""

from llm_orchestrator import LLMOrchestrator


def main() -> None:
    """Demonstrate streaming requests."""
    orchestrator = LLMOrchestrator("config.yaml")

    print("=" * 60)
    print("LLM Orchestrator - Streaming Example")
    print("=" * 60)

    print("\nSending streaming request...")
    print("Response: ", end="", flush=True)

    # Send streaming request
    for chunk in orchestrator.send_streaming_request(
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {
                "role": "user",
                "content": "Count from 1 to 5, one number per line.",
            },
        ],
        temperature=0.5,
        max_tokens=100,
    ):
        print(chunk, end="", flush=True)

    print("\n")  # New line after streaming

    # Show cost
    print(f"Total session cost: ${orchestrator.get_session_cost():.4f}")

    print("\n" + "=" * 60)
    print("Streaming example completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
