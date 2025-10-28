"""Cost tracking example for LLM Orchestrator."""

from llm_orchestrator import LLMOrchestrator


def main() -> None:
    """Demonstrate cost tracking features."""
    orchestrator = LLMOrchestrator("config.yaml")

    print("=" * 60)
    print("LLM Orchestrator - Cost Tracking Example")
    print("=" * 60)

    # Send several requests
    print("\n1. Sending multiple requests...")

    for i in range(3):
        print(f"\nRequest {i+1}:")
        response = orchestrator.send_request(
            messages=[
                {"role": "user", "content": f"What is {i+1} + {i+1}? Brief answer."}
            ],
            temperature=0.7,
            max_tokens=20,
        )

        print(f"Response: {response.content}")
        print(f"Tokens: {response.tokens_used['total']}")

    # Get session cost
    print("\n2. Session Cost Summary:")
    session_cost = orchestrator.get_session_cost()
    print(f"Total session cost: ${session_cost:.4f}")

    # Get detailed usage report
    print("\n3. Detailed Usage Report:")
    report = orchestrator.get_usage_report()

    print(f"\nSummary:")
    print(f"  Total requests: {report['summary']['total_requests']}")
    print(f"  Total tokens: {report['summary']['total_tokens']}")
    print(f"  Total cost: ${report['summary']['total_cost']:.4f}")

    print(f"\nBy Provider:")
    for provider, stats in report["by_provider"].items():
        print(f"  {provider}:")
        print(f"    Requests: {stats['requests']}")
        print(f"    Tokens: {stats['tokens']}")
        print(f"    Cost: ${stats['cost']:.4f}")

    print(f"\nBy Model:")
    for model, stats in report["by_model"].items():
        print(f"  {model}:")
        print(f"    Requests: {stats['requests']}")
        print(f"    Cost: ${stats['cost']:.4f}")

    # Export to CSV
    print("\n4. Exporting cost data to CSV...")
    orchestrator.export_costs_to_csv("usage_report.csv")
    print("✓ Cost data exported to usage_report.csv")

    print("\n" + "=" * 60)
    print("Cost tracking example completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
