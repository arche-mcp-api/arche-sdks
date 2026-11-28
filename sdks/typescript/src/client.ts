// The Arche client: authentication, the canonical envelopes, errors, and
// helpers for replay tokens and snapshot hashes. Every operation is a method
// generated from the published OpenAPI document (src/generated/operations.ts).
import { Operations, type Transport } from './generated/operations.js';

/** The success envelope every non-paginated route returns. */
export interface SuccessEnvelope<T> {
  data: T;
}

/** The envelope every paginated route returns. */
export interface PaginatedEnvelope<T> {
  page: number;
  page_size: number;
  total: number;
  items: T[];
}

/** The error envelope every route returns on failure. */
export interface ErrorEnvelope {
  error: {
    code: string;
    http_status: number;
    message: string;
    trace_id?: string | null;
    details?: Record<string, unknown> | null;
  };
}

/** A request the API answered with an error envelope. */
export class ArcheApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly traceId: string | null;
  readonly details: Record<string, unknown> | null;

  constructor(status: number, envelope: Partial<ErrorEnvelope> | undefined) {
    const error = envelope?.error;
    super(error?.message ?? `Arche request failed with HTTP ${status}`);
    this.name = 'ArcheApiError';
    this.status = status;
    this.code = error?.code ?? 'HTTP_ERROR';
    this.traceId = error?.trace_id ?? null;
    this.details = error?.details ?? null;
  }
}

export interface ArcheClientOptions {
  /** API key, sent as X-Api-Key. Defaults to the ARCHE_API_KEY environment variable. */
  apiKey?: string;
  /** Defaults to https://api.arche.fi. */
  baseUrl?: string;
  /** A fetch implementation; the global fetch by default. */
  fetch?: typeof fetch;
}

const DEFAULT_BASE_URL = 'https://api.arche.fi';
/** The public page that verifies a replay token without a key. */
export const PUBLIC_VERIFY_URL = 'https://arche.fi/verify/';

function environmentKey(): string | undefined {
  const env = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env;
  return env?.ARCHE_API_KEY;
}

function queryString(query: Record<string, unknown> | undefined): string {
  if (!query) return '';
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) {
    if (value === undefined || value === null) continue;
    for (const item of Array.isArray(value) ? value : [value]) {
      params.append(name, String(item));
    }
  }
  const text = params.toString();
  return text ? `?${text}` : '';
}

/** The Arche client. */
export class Arche extends Operations {
  protected readonly transport: Transport;

  constructor(options: ArcheClientOptions = {}) {
    super();
    const apiKey = options.apiKey ?? environmentKey();
    const baseUrl = (options.baseUrl ?? DEFAULT_BASE_URL).replace(/\/+$/, '');
    const fetchImpl = options.fetch ?? globalThis.fetch.bind(globalThis);
    this.transport = {
      async request<R>(
        method: string,
        path: string,
        requestOptions: { query?: Record<string, unknown>; body?: unknown } = {},
      ): Promise<R> {
        const headers: Record<string, string> = { Accept: 'application/json' };
        if (apiKey) headers['X-Api-Key'] = apiKey;
        if (requestOptions.body !== undefined) headers['Content-Type'] = 'application/json';
        const response = await fetchImpl(`${baseUrl}${path}${queryString(requestOptions.query)}`, {
          method,
          headers,
          body: requestOptions.body === undefined ? undefined : JSON.stringify(requestOptions.body),
        });
        const text = await response.text();
        const parsed: unknown = text ? JSON.parse(text) : undefined;
        if (!response.ok) {
          throw new ArcheApiError(response.status, parsed as Partial<ErrorEnvelope> | undefined);
        }
        return parsed as R;
      },
    };
  }

  /** Re-run a replay token against current data; resolves to the verification. */
  verifyReplayToken(replayToken: string): Promise<unknown> {
    return this.transport.request('GET', `/v1/query/verify/${encodeURIComponent(replayToken)}`);
  }

  /** Look a snapshot hash up: which as-of snapshot it identifies, if any. */
  verifySnapshotHash(snapshotHash: string): Promise<unknown> {
    return this.transport.request(
      'GET',
      `/v1/query/verify-snapshot/${encodeURIComponent(snapshotHash)}`,
    );
  }
}

/** The public URL that verifies a replay token without a key. */
export function verifyUrl(replayToken: string): string {
  return `${PUBLIC_VERIFY_URL}${encodeURIComponent(replayToken)}`;
}

/** Return the replay token a response carries, wherever the route puts it. */
export function replayTokenOf(response: unknown): string | null {
  return findString(response, 'replay_token');
}

/** Return the snapshot hash a response carries, wherever the route puts it. */
export function snapshotHashOf(response: unknown): string | null {
  return findString(response, 'snapshot_hash');
}

function findString(value: unknown, key: string, depth = 0): string | null {
  if (depth > 6 || value === null || typeof value !== 'object') return null;
  const record = value as Record<string, unknown>;
  if (typeof record[key] === 'string') return record[key] as string;
  for (const nested of ['data', 'meta', 'manifest', '_meta']) {
    const found = findString(record[nested], key, depth + 1);
    if (found) return found;
  }
  return null;
}
