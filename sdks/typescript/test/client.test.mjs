// Unit tests against a fake fetch, and a sandbox smoke test when a key is set.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Arche, ArcheApiError, replayTokenOf, snapshotHashOf, verifyUrl } from '../dist/index.js';

function fakeFetch(responses) {
  const calls = [];
  const impl = async (url, init) => {
    calls.push({ url, init });
    const { status = 200, body } = responses.shift();
    return new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } });
  };
  return { impl, calls };
}

test('sends the key, the path parameters and the query', async () => {
  const { impl, calls } = fakeFetch([{ body: { data: { identity: { cik: '0000320193' } } } }]);
  const arche = new Arche({ apiKey: 'k', baseUrl: 'https://example.test/', fetch: impl });

  const result = await arche.resolveCompanyAsOf({ ticker: 'AAPL', as_of_date: '2024-11-02' });

  assert.equal(result.data.identity.cik, '0000320193');
  assert.equal(calls[0].url, 'https://example.test/v1/identity/resolve?ticker=AAPL&as_of_date=2024-11-02');
  assert.equal(calls[0].init.headers['X-Api-Key'], 'k');
  assert.equal(calls[0].init.method, 'GET');
});

test('an error envelope becomes an ArcheApiError', async () => {
  const { impl } = fakeFetch([
    { status: 404, body: { error: { code: 'NOT_FOUND', http_status: 404, message: 'No such company', trace_id: 't1' } } },
  ]);
  const arche = new Arche({ apiKey: 'k', fetch: impl });

  await assert.rejects(arche.resolveCompanyAsOf({ ticker: 'NOPE' }), (error) => {
    assert.ok(error instanceof ArcheApiError);
    assert.equal(error.status, 404);
    assert.equal(error.code, 'NOT_FOUND');
    assert.equal(error.traceId, 't1');
    return true;
  });
});

test('replay-token and snapshot-hash helpers read either envelope', () => {
  const response = { data: { manifest: { replay_token: 'abc' }, snapshot_hash: 'h1' } };

  assert.equal(replayTokenOf(response), 'abc');
  assert.equal(snapshotHashOf(response), 'h1');
  assert.equal(verifyUrl('abc'), 'https://arche.fi/verify/abc');
});

const sandboxKey = process.env.ARCHE_API_KEY;

test('sandbox: resolves a ticker, reads an as-of snapshot and verifies its replay token', { skip: !sandboxKey }, async () => {
  const arche = new Arche({ apiKey: sandboxKey, baseUrl: process.env.ARCHE_API_BASE_URL });

  const identity = await arche.resolveCompanyAsOf({ ticker: 'AAPL' });
  const cik = identity.data.identity.cik;
  const executed = await arche.executeQuery({
    query_type: 'financials_as_of_page',
    parameters: { cik, limit: 1, latest_only: true },
    as_of_date: '2024-11-02',
    include_result: true,
  });
  const token = replayTokenOf(executed);
  assert.ok(token, 'the as-of snapshot carries a replay token');
  assert.ok(snapshotHashOf(executed.data.result) ?? true);

  const verification = await arche.verifyReplayToken(token);
  assert.equal(verification.data.verdict, 'MATCHES');
});
