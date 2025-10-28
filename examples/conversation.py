"""Multi-turn conversation example for LLM Orchestrator."""

from llm_orchestrator import LLMOrchestrator


def main() -> None:
    """Demonstrate multi-turn conversations."""
    orchestrator = LLMOrchestrator("config.yaml")

    print("=" * 60)
    print("LLM Orchestrator - Multi-Turn Conversation Example")
    print("=" * 60)

    # Initialize conversation with system message
    conversation = [
        {"role": "system", "content": "You are a helpful math tutor."},
    ]

    # First question
    print("\n1. First question:")
    user_message = "What is 5 + 3?"
    print(f"User: {user_message}")

    conversation.append({"role": "user", "content": user_message})

    response = orchestrator.send_request(
        messages=conversation, temperature=0.7, max_tokens=100
    )

    print(f"Assistant: {response.content}")

    # Add assistant response to conversation
    conversation.append({"role": "assistant", "content": response.content})

    # Second question
    print("\n2. Follow-up question:")
    user_message = "Now multiply that result by 2."
    print(f"User: {user_message}")

    conversation.append({"role": "user", "content": user_message})

    response = orchestrator.send_request(
        messages=conversation, temperature=0.7, max_tokens=100
    )

    print(f"Assistant: {response.content}")

    # Add to conversation
    conversation.append({"role": "assistant", "content": response.content})

    # Third question
    print("\n3. Another follow-up:")
    user_message = "What operations did we just perform?"
    print(f"User: {user_message}")

    conversation.append({"role": "user", "content": user_message})

    response = orchestrator.send_request(
        messages=conversation, temperature=0.7, max_tokens=150
    )

    print(f"Assistant: {response.content}")

    # Show conversation summary
    print("\n4. Conversation Summary:")
    print(f"Total turns: {len([m for m in conversation if m['role'] == 'user'])}")
    print(f"Total session cost: ${orchestrator.get_session_cost():.4f}")

    print("\n" + "=" * 60)
    print("Conversation example completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
