# Contributing to WhatsApp Agent

Thank you for considering contributing to WhatsApp Agent! We welcome contributions of all kinds: bug fixes, feature additions, documentation improvements, and more.

## Development Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/ivanjay233/whatsapp-agent.git
   cd whatsapp-agent
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install in development mode:**
   ```bash
   make install-dev
   ```

4. **Run the tests:**
   ```bash
   make test
   ```

## Code Style

We use [Ruff](https://docs.astral.sh/ruff/) for linting and formatting.

```bash
make lint    # Check for issues
make format  # Auto-format code
```

## Commit Guidelines

- Use conventional commit messages: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, etc.
- Keep commits focused on a single change.
- Write descriptive commit messages explaining *why* a change was made.

## Pull Request Process

1. Fork the repository and create your branch from `main`.
2. Add tests for any new functionality.
3. Ensure all tests pass (`make test`).
4. Ensure linting passes (`make lint`).
5. Update documentation if needed.
6. Submit a pull request with a clear description of changes.

## Testing

We use `pytest` with `pytest-asyncio` for async tests.

```bash
make test                    # Run all tests
python -m pytest tests/ -v   # Verbose output
python -m pytest tests/ -k "client"  # Run specific test group
```

## Project Structure

```
whatsapp-agent/
├── whatsapp_agent/
│   ├── __init__.py      # Package exports and version
│   ├── client.py        # WhatsApp Cloud API client
│   ├── handler.py       # Webhook handler and message router
│   ├── media.py         # Media upload/download
│   ├── models.py        # Pydantic data models
│   ├── templates.py     # Message template management
│   └── cli.py           # Command-line interface
├── tests/
│   ├── __init__.py
│   └── test_client.py   # Comprehensive test suite
├── examples/
│   ├── config.yaml.example
│   └── send_message.py
├── pyproject.toml
├── Makefile
├── README.md
└── CONTRIBUTING.md
```

## Adding New Features

1. **Models**: Add Pydantic models in `models.py` for new data structures.
2. **Client**: Add methods to `client.py` for new API operations.
3. **CLI**: Add Click commands in `cli.py` for new operations.
4. **Tests**: Add corresponding tests in `tests/test_client.py`.

## Reporting Issues

When reporting bugs, please include:

- Python version and OS
- Version of whatsapp-agent (pip show whatsapp-agent)
- Minimal reproduction steps
- Expected vs actual behavior

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
