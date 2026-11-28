# crewai-arche

Arche's SEC financial data as CrewAI tools: resolve a ticker, list a company's
normalized statements, read them exactly as they were known on a past date,
and verify an earlier answer by its replay token.

```python
from crewai_arche import arche_tools

tools = arche_tools(api_key="ak_...")
```

Get a free sandbox key at https://docs.arche.fi. Apache-2.0.
