---
name: build-agent-tool
description: Scaffolds a new tool or function for the AI agent with input validation and pytest tests. Use when adding new capabilities or API integrations to the agent.
---

# Build Agent Tool Workflow
1. Define clear input/output schemas using Pydantic or type hints.
2. Implement the tool logic with explicit error handling and timeouts.
3. Add a corresponding unit test in `tests/` covering normal execution and failure cases.
4. Run `pytest` to verify everything passes before finishing.