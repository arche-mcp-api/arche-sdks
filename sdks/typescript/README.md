# arche-sdk (TypeScript)

A thin TypeScript client for [Arche](https://docs.arche.fi):
point-in-time SEC financial statements, every value with its filing, and
replay tokens anyone can re-check.

```bash
npm install arche-sdk
```

```ts
import { Arche, replayTokenOf, verifyUrl } from 'arche-sdk';

const arche = new Arche({ apiKey: process.env.ARCHE_API_KEY });

const { data } = await arche.resolveCompanyAsOf({ ticker: 'AAPL' });
const executed = await arche.executeQuery({
  query_type: 'financials_as_of_page',
  parameters: { cik: data.identity.cik, limit: 1, latest_only: true },
  as_of_date: '2024-11-02',
});
const token = replayTokenOf(executed)!;
const verification = await arche.verifyReplayToken(token); // verdict: MATCHES
console.log(verifyUrl(token)); // a page that re-checks it without a key
```

Every public operation is a method named for its OpenAPI `operationId`, with
typed path, query and body arguments and a typed response envelope; every
schema is exported as a type under `Schemas`. A failed request throws
`ArcheApiError` carrying the error envelope's `code`, `status`, `traceId` and
`details`. The client sends the key as `X-Api-Key` and reads `ARCHE_API_KEY`
when no key is given.

The methods and types are generated from the OpenAPI document production
serves by `scripts/generate_typescript_sdk.py` when the package is published;
the publish workflow releases a new version whenever that document changes. Licensed under the Apache License 2.0.
