"""Basic usage example for LLM Orchestrator."""

from llm_orchestrator import LLMOrchestrator


def main() -> None:
    """Demonstrate basic usage."""
    # Initialize orchestrator with config file
    orchestrator = LLMOrchestrator("config.yaml")

    print("=" * 60)
    print("LLM Orchestrator - Basic Usage Example")
    print("=" * 60)

    # Send a simple request
    print("\n1. Sending a basic request...")

    response = orchestrator.send_request(
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "What is 2+2? Answer briefly."},
        ],
        temperature=0.7,
        max_tokens=50,
    )

    print(f"Response: {response.content}")
    print(f"Model: {response.model}")
    print(f"Provider: {response.provider}")
    print(f"Tokens used: {response.tokens_used}")

    # Check cost
    print(f"\nCost for this request: ${orchestrator.get_session_cost():.4f}")

    # Send another request
    print("\n2. Sending another request...")

    response = orchestrator.send_request(
        messages=[
            {"role": "user", "content": "What is the capital of France? One word answer."}
        ],
        temperature=0.5,
        max_tokens=20,
    )

    print(f"Response: {response.content}")

    # Check total session cost
    print(f"\nTotal session cost: ${orchestrator.get_session_cost():.4f}")

    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
