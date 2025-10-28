# LLM Orchestrator

A production-ready Python library for multi-provider LLM orchestration with unified interfaces to OpenAI, Anthropic, and Google Gemini models. Features include dynamic model discovery, intelligent fallback, comprehensive cost tracking, and full type safety.

[![CI](https://github.com/awoods187/python-llm-orchestrator/workflows/CI/badge.svg)](https://github.com/awoods187/python-llm-orchestrator/actions)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## Features

- **🔌 Multi-Provider Support**: Unified interface for OpenAI, Anthropic, and Google Gemini
- **🔄 Intelligent Fallback**: Automatic fallback to alternative models within the same provider
- **📊 Cost Tracking**: Comprehensive usage and cost tracking with CSV export
- **🔍 Model Discovery**: Dynamic model list fetching from provider APIs
- **⚡ Streaming Support**: Both standard and streaming request patterns
- **🎯 Type Safe**: Full type hints throughout for better IDE support
- **🧪 Well Tested**: Comprehensive test suite with >90% coverage
- **📝 Configurable**: YAML-based configuration with environment variable support

## Installation

```bash
pip install llm-orchestrator
```

Or install from source:

```bash
git clone https://github.com/awoods187/python-llm-orchestrator.git
cd python-llm-orchestrator
pip install -e .
```

## Quick Start

### 1. Create Configuration File

Create a `config.yaml` file:

```yaml
active_provider: "openai"
active_model: "gpt-4"

providers:
  openai:
    api_key: "${OPENAI_API_KEY}"
    fallback_models:
      - "gpt-4"
      - "gpt-3.5-turbo"

  anthropic:
    api_key: "${ANTHROPIC_API_KEY}"
    fallback_models:
      - "claude-3-opus-20240229"
      - "claude-3-sonnet-20240229"

  gemini:
    api_key: "${GEMINI_API_KEY}"
    fallback_models:
      - "gemini-pro"

cost_tracking:
  enabled: true
  log_path: "./llm_costs.log"
```

### 2. Set Environment Variables

```bash
export OPENAI_API_KEY="your-openai-key"
export ANTHROPIC_API_KEY="your-anthropic-key"
export GEMINI_API_KEY="your-gemini-key"
```

### 3. Use the Orchestrator

```python
from llm_orchestrator import LLMOrchestrator

# Initialize
orchestrator = LLMOrchestrator("config.yaml")

# Send a request
response = orchestrator.send_request(
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is 2+2?"}
    ],
    temperature=0.7
)

print(f"Response: {response.content}")
print(f"Tokens: {response.tokens_used}")
print(f"Cost: ${orchestrator.get_session_cost():.4f}")
```

## Usage Examples

### Basic Request

```python
from llm_orchestrator import LLMOrchestrator

orchestrator = LLMOrchestrator("config.yaml")

response = orchestrator.send_request(
    messages=[{"role": "user", "content": "Hello!"}],
    temperature=0.7,
    max_tokens=100
)

print(response.content)
```

### Streaming Request

```python
print("Streaming response: ", end="", flush=True)

for chunk in orchestrator.send_streaming_request(
    messages=[{"role": "user", "content": "Count to 10"}],
    temperature=0.5
):
    print(chunk, end="", flush=True)

print()  # New line
```

### Model Discovery

```python
# Refresh model lists from APIs
orchestrator.refresh_models()

# Get available models for a provider
openai_models = orchestrator.get_available_models("openai")
print(f"Available OpenAI models: {openai_models}")

# Get models for all providers
for provider in ["openai", "anthropic", "gemini"]:
    models = orchestrator.get_available_models(provider)
    print(f"{provider}: {len(models)} models available")
```

### Cost Tracking

```python
# Get session cost
session_cost = orchestrator.get_session_cost()
print(f"Total session cost: ${session_cost:.4f}")

# Get detailed usage report
report = orchestrator.get_usage_report()
print(f"Total requests: {report['summary']['total_requests']}")
print(f"Total tokens: {report['summary']['total_tokens']}")
print(f"Total cost: ${report['summary']['total_cost']:.4f}")

# Export to CSV
orchestrator.export_costs_to_csv("usage_report.csv")
```

### Automatic Fallback

The orchestrator automatically falls back to the next model in the `fallback_models` list if a request fails:

```python
# If gpt-4 fails, automatically tries gpt-3.5-turbo
# Configured in config.yaml:
#   fallback_models:
#     - "gpt-4"
#     - "gpt-3.5-turbo"

response = orchestrator.send_request(
    messages=[{"role": "user", "content": "Hello"}]
)
# Uses first available model from fallback list
```

### Multi-Turn Conversations

```python
conversation = [
    {"role": "system", "content": "You are a helpful math tutor."},
    {"role": "user", "content": "What is 2+2?"},
]

response = orchestrator.send_request(messages=conversation)
print(response.content)

# Continue the conversation
conversation.append({"role": "assistant", "content": response.content})
conversation.append({"role": "user", "content": "And what is 3+3?"})

response = orchestrator.send_request(messages=conversation)
print(response.content)
```

## Configuration Reference

### Configuration File Structure

```yaml
# Required: Active provider and model
active_provider: "openai"  # Options: openai, anthropic, gemini
active_model: "gpt-4"      # Must be in provider's fallback_models

# Required: Provider configurations
providers:
  <provider_name>:
    api_key: "your-api-key"           # Or "${ENV_VAR_NAME}"
    fallback_models: ["model1", ...]  # List of models to try in order

# Optional: Cost tracking configuration
cost_tracking:
  enabled: true                       # Enable/disable cost tracking
  log_path: "./llm_costs.log"        # Path to log file
```

### Environment Variable Resolution

Use `${VAR_NAME}` syntax to reference environment variables:

```yaml
providers:
  openai:
    api_key: "${OPENAI_API_KEY}"  # Resolved from environment
```

### Provider-Specific Models

**OpenAI Models**:
- `gpt-4`, `gpt-4-turbo`
- `gpt-3.5-turbo`, `gpt-3.5-turbo-16k`

**Anthropic Models**:
- `claude-3-opus-20240229`
- `claude-3-sonnet-20240229`
- `claude-3-haiku-20240307`
- `claude-2.1`, `claude-2.0`
- `claude-instant-1.2`

**Google Gemini Models**:
- `gemini-pro`
- `gemini-pro-vision`

## API Reference

### LLMOrchestrator

Main orchestration class.

#### `__init__(config_path: str)`

Initialize orchestrator with configuration file.

**Parameters**:
- `config_path` (str): Path to YAML configuration file

**Raises**:
- `ConfigurationError`: If configuration is invalid

#### `send_request(...) -> LLMResponse`

Send non-streaming request with automatic fallback.

**Parameters**:
- `messages` (List[Dict[str, str]]): Message list with "role" and "content"
- `temperature` (float): Sampling temperature (default: 0.7)
- `max_tokens` (Optional[int]): Maximum tokens to generate
- `**kwargs`: Additional provider-specific parameters

**Returns**:
- `LLMResponse`: Normalized response object

**Raises**:
- `AllFallbacksFailedError`: If all fallback models fail

#### `send_streaming_request(...) -> Iterator[str]`

Send streaming request with automatic fallback.

**Parameters**: Same as `send_request`

**Yields**:
- `str`: Content chunks

#### `get_available_models(provider_name: str) -> List[str]`

Get available models for a provider.

**Parameters**:
- `provider_name` (str): Name of the provider

**Returns**:
- `List[str]`: List of model identifiers

#### `refresh_models(provider_name: Optional[str] = None)`

Refresh model lists from provider APIs.

**Parameters**:
- `provider_name` (Optional[str]): Specific provider or None for all

#### `get_session_cost() -> float`

Get total cost for current session.

**Returns**:
- `float`: Total cost in dollars

#### `get_usage_report() -> Dict`

Get detailed usage report with aggregations.

**Returns**:
- `Dict`: Usage statistics by provider, model, and session

#### `export_costs_to_csv(output_path: str)`

Export cost tracking data to CSV.

**Parameters**:
- `output_path` (str): Path to output CSV file

### LLMResponse

Response object returned by `send_request`.

**Attributes**:
- `content` (str): Response text
- `model` (str): Model used for generation
- `tokens_used` (Dict[str, int]): Token usage with "prompt", "completion", "total"
- `provider` (str): Provider name
- `raw_response` (Optional[Dict]): Raw provider response

## Testing

### Run All Tests

```bash
pytest
```

### Run with Coverage

```bash
pytest --cov=llm_orchestrator --cov-report=html
```

### Run Integration Tests Only

Integration tests require real API keys:

```bash
# Set API keys
export OPENAI_API_KEY="your-key"
export ANTHROPIC_API_KEY="your-key"
export GEMINI_API_KEY="your-key"

# Run integration tests
pytest -m integration
```

### Run Unit Tests Only

```bash
pytest -m "not integration"
```

## Development

### Setup Development Environment

```bash
# Clone repository
git clone https://github.com/awoods187/python-llm-orchestrator.git
cd python-llm-orchestrator

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dev dependencies
pip install -e ".[dev]"
```

### Code Quality

```bash
# Format code
black llm_orchestrator/

# Type checking
mypy llm_orchestrator/

# Linting
ruff check llm_orchestrator/
```

## Architecture

### Design Patterns

- **Adapter Pattern**: Each provider has an adapter implementing `BaseLLMProvider`
- **Registry Pattern**: `ModelRegistry` manages model discovery and caching
- **Strategy Pattern**: Provider selection via configuration

### Project Structure

```
llm_orchestrator/
├── __init__.py              # Public API
├── orchestrator.py          # Main orchestration logic
├── cost_tracker.py          # Cost tracking and reporting
├── exceptions.py            # Custom exceptions
├── providers/
│   ├── base.py             # Abstract base class
│   ├── openai_adapter.py   # OpenAI implementation
│   ├── anthropic_adapter.py # Anthropic implementation
│   └── gemini_adapter.py    # Gemini implementation
├── models/
│   └── registry.py         # Model discovery and caching
├── config/
│   └── manager.py          # Configuration management
└── tests/                  # Test suite
```

## Pricing Information

Cost tracking uses the following pricing (as of implementation):

| Provider | Model | Input ($/1M tokens) | Output ($/1M tokens) |
|----------|-------|---------------------|----------------------|
| OpenAI | GPT-4 | $30.00 | $60.00 |
| OpenAI | GPT-3.5-turbo | $0.50 | $1.50 |
| Anthropic | Claude 3 Opus | $15.00 | $75.00 |
| Anthropic | Claude 3 Sonnet | $3.00 | $15.00 |
| Anthropic | Claude 3 Haiku | $0.25 | $1.25 |
| Gemini | Gemini Pro | $0.50 | $1.50 |

**Note**: Pricing may change. Verify current rates with providers.

## Limitations

- **No Cross-Provider Fallback**: Fallback only works within the same provider
- **No Fine-Tuned Models**: Only base models are supported
- **No Request Queuing**: Requests are synchronous (no built-in rate limiting)
- **Manual Model Refresh**: Model lists are cached and require manual refresh

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Write tests for your changes
4. Ensure all tests pass (`pytest`)
5. Format code (`black .`)
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Changelog

### Version 0.1.0 (Initial Release)

- Multi-provider support (OpenAI, Anthropic, Gemini)
- Intelligent within-provider fallback
- Comprehensive cost tracking
- Dynamic model discovery
- Streaming support
- Full type hints
- Extensive test coverage

## Support

For issues, questions, or contributions:

- **Issues**: [GitHub Issues](https://github.com/awoods187/python-llm-orchestrator/issues)
- **Discussions**: [GitHub Discussions](https://github.com/awoods187/python-llm-orchestrator/discussions)

## Acknowledgments

Built with:
- [OpenAI Python SDK](https://github.com/openai/openai-python)
- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python)
- [Google Generative AI](https://github.com/google/generative-ai-python)
- [Pydantic](https://github.com/pydantic/pydantic)
