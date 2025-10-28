# Quick Start Guide

Get up and running with LLM Orchestrator in 5 minutes.

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Create Configuration

```bash
# Copy example config
cp config.example.yaml config.yaml
```

Edit `config.yaml` and add your API keys:

```yaml
active_provider: "openai"
active_model: "gpt-3.5-turbo"  # Use cheapest model for testing

providers:
  openai:
    api_key: "${OPENAI_API_KEY}"
    fallback_models:
      - "gpt-3.5-turbo"
```

## Step 3: Set Environment Variables

```bash
export OPENAI_API_KEY="your-openai-api-key-here"
```

## Step 4: Test Installation

Create `test.py`:

```python
from llm_orchestrator import LLMOrchestrator

# Initialize
orchestrator = LLMOrchestrator("config.yaml")

# Send request
response = orchestrator.send_request(
    messages=[{"role": "user", "content": "Say hello!"}],
    temperature=0.7,
    max_tokens=20
)

print(f"Response: {response.content}")
print(f"Cost: ${orchestrator.get_session_cost():.6f}")
```

Run it:

```bash
python3 test.py
```

Expected output:
```
Response: Hello! How can I assist you today?
Cost: $0.000045
```

## Step 5: Try Examples

```bash
# Basic usage
python3 examples/basic_usage.py

# Streaming
python3 examples/streaming_example.py

# Cost tracking
python3 examples/cost_tracking.py
```

## Common Issues

### Issue: ImportError

**Problem**: `ModuleNotFoundError: No module named 'llm_orchestrator'`

**Solution**: Install in development mode:
```bash
pip install -e .
```

### Issue: Configuration Error

**Problem**: `ConfigurationError: Environment variable 'OPENAI_API_KEY' not found`

**Solution**: Set environment variable:
```bash
export OPENAI_API_KEY="your-key-here"
```

### Issue: Provider Authentication Error

**Problem**: `ProviderError: OpenAI authentication failed`

**Solution**: Verify your API key is correct and active.

## Next Steps

- Read the [README.md](README.md) for complete documentation
- Explore [examples/](examples/) for more use cases
- Run tests: `pytest -m "not integration"`
- Check [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) for architecture details

## Need Help?

- Check the README.md for full API reference
- Review example scripts in `examples/`
- Open an issue on GitHub

---

**You're all set!** Start building with LLM Orchestrator.
