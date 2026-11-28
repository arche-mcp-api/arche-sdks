# langchain-arche

Arche's SEC financial data as LangChain tools: resolve a ticker, list a company's
normalized statements, read them exactly as they were known on a past date,
and verify an earlier answer by its replay token.

```python
from langchain_arche import arche_tools

tools = arche_tools(api_key="ak_...")
```

Docs: https://docs.arche.fi/sdks/langchain. Create a key at https://app.arche.fi/keys. Apache-2.0.
