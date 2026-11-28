# Arche SDKs

Source for Arche's client libraries: SEC fundamentals your AI can cite and prove.

| Package | Install | Docs |
| --- | --- | --- |
| [`sdks/python`](https://github.com/arche-mcp-api/arche-sdks/tree/main/sdks/python) | `pip install arche-sdk` | [Python SDK](https://docs.arche.fi/sdks/python) |
| [`sdks/typescript`](https://github.com/arche-mcp-api/arche-sdks/tree/main/sdks/typescript) | `npm install arche-sdk` | [TypeScript SDK](https://docs.arche.fi/sdks/typescript) |
| [`sdks/langchain-arche`](https://github.com/arche-mcp-api/arche-sdks/tree/main/sdks/langchain-arche) | `pip install langchain-arche` | [LangChain tools](https://docs.arche.fi/sdks/langchain) |
| [`sdks/llama-index-tools-arche`](https://github.com/arche-mcp-api/arche-sdks/tree/main/sdks/llama-index-tools-arche) | `pip install llama-index-tools-arche` | [Package README](https://github.com/arche-mcp-api/arche-sdks/tree/main/sdks/llama-index-tools-arche) |
| [`sdks/crewai-arche`](https://github.com/arche-mcp-api/arche-sdks/tree/main/sdks/crewai-arche) | `pip install crewai-arche` | [Package README](https://github.com/arche-mcp-api/arche-sdks/tree/main/sdks/crewai-arche) |

Every client reads its key from `ARCHE_API_KEY`. Get one at [arche.fi](https://arche.fi?utm_source=github&utm_medium=arche-sdks).

The TypeScript client's methods are generated from Arche's public OpenAPI document by
[`scripts/generate_typescript_sdk.py`](https://github.com/arche-mcp-api/arche-sdks/blob/main/scripts/generate_typescript_sdk.py). Run it before building:

```bash
python3 scripts/generate_typescript_sdk.py --openapi https://api.arche.fi/openapi.json
```

## Contributing

This repository is synced automatically from Arche's main repository, and each sync replaces its
contents. Issues are welcome here. A pull request opened here is not merged directly: an accepted
change is made upstream and arrives with the next sync.

## License

Apache License 2.0. See [LICENSE](https://github.com/arche-mcp-api/arche-sdks/blob/main/LICENSE).
