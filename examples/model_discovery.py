"""Model discovery example for LLM Orchestrator."""

from llm_orchestrator import LLMOrchestrator


def main() -> None:
    """Demonstrate model discovery features."""
    orchestrator = LLMOrchestrator("config.yaml")

    print("=" * 60)
    print("LLM Orchestrator - Model Discovery Example")
    print("=" * 60)

    # Refresh models from all providers
    print("\n1. Refreshing model lists from all providers...")
    orchestrator.refresh_models()
    print("✓ Model lists refreshed")

    # Get available models for each provider
    print("\n2. Available models by provider:")

    providers = ["openai", "anthropic", "gemini"]

    for provider in providers:
        try:
            models = orchestrator.get_available_models(provider)
            print(f"\n{provider.upper()}:")
            print(f"  Total models: {len(models)}")

            # Show first 5 models
            for model in models[:5]:
                print(f"  - {model}")

            if len(models) > 5:
                print(f"  ... and {len(models) - 5} more")

        except Exception as e:
            print(f"\n{provider.upper()}: Error - {e}")

    # Refresh a specific provider
    print("\n3. Refreshing only OpenAI models...")
    orchestrator.refresh_models("openai")
    print("✓ OpenAI models refreshed")

    print("\n" + "=" * 60)
    print("Model discovery example completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()
