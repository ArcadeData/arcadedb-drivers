import { readFileSync, readdirSync } from "node:fs";
import { describe, expect, it, vi } from "vitest";
import { ArcadeDBError, createClient } from "../src/index.js";
import type { IsolationLevel } from "../src/index.js";

function jsonResponse(body: unknown, status: number, extraHeaders: Record<string, string> = {}): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json", ...extraHeaders },
  });
}

function noContent(status = 204, extraHeaders: Record<string, string> = {}): Response {
  return new Response(null, { status, headers: extraHeaders });
}

describe("ArcadeDBDatabase.query", () => {
  it("returns the whole envelope, including truncated, and does not unwrap to result", async () => {
    const fetchMock = vi.fn(async () =>
      jsonResponse({ result: [{ name: "a" }], limit: 100, returned: 1, truncated: true }, 200),
    );
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const envelope = await server.db("mydb").query({ language: "sql", command: "SELECT FROM V" });

    expect(envelope).toEqual({ result: [{ name: "a" }], limit: 100, returned: 1, truncated: true });
  });

  it("returns the facets of a SELECT ... FACETS answer", async () => {
    const facets = {
      meta: { exact: true, totalCount: 1 },
      tags: { source: "scan", type: "terms", buckets: [{ value: "a", count: 1 }], missing: 0, otherCount: 0 },
    };
    const fetchMock = vi.fn(async () => jsonResponse({ result: [], limit: 1, returned: 0, truncated: false, facets }, 200));
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const envelope = await server.db("mydb").command({ language: "sql", command: "SELECT FROM V FACETS tags TERMS" });

    expect(envelope.facets).toEqual(facets);
  });

  it("surfaces every QueryResponse property the contract declares", async () => {
    // toEnvelope copies an explicit list of fields, so a property added by a contract refresh is
    // silently dropped unless something compares the list with the contract (as `facets` was).
    const dir = new URL("../../../../contracts/", import.meta.url);
    const file = readdirSync(dir).find((name) => /^arcadedb-openapi-.*\.json$/.test(name))!;
    const contract = JSON.parse(readFileSync(new URL(file, dir), "utf8"));
    const declared: string[] = Object.keys(contract.components.schemas.QueryResponse.properties).sort();
    const body = { result: [], limit: 1, returned: 0, truncated: false, explain: "plan", explainPlan: {}, facets: {} };
    const fetchMock = vi.fn(async () => jsonResponse(body, 200));
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const envelope = await server.db("mydb").query({ language: "sql", command: "SELECT FROM V" });

    expect(Object.keys(envelope).sort()).toEqual(declared);
  });

  it("rejects a graph-serializer result object instead of passing it off as rows", async () => {
    // 26.10.1 widened QueryResponse.result into `rows[] | { vertices, edges }`.
    // `toEnvelope`'s `as T[]` cast satisfies the compiler on either arm, so without an explicit
    // check the object would reach the caller wearing an array's type and blow up at their first
    // `.map`. This client never sends `serializer`, so the shape is unreachable today - the test
    // pins the failure mode for the day it is not.
    const fetchMock = vi.fn(async () =>
      jsonResponse({ result: { vertices: [], edges: [] }, limit: 100, returned: 0, truncated: false }, 200),
    );
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await expect(server.db("mydb").query({ language: "sql", command: "SELECT FROM V" })).rejects.toThrow(ArcadeDBError);
  });

  it("POSTs to /api/v1/query/{database} with language, command and params in the body", async () => {
    let capturedRequest: Request | undefined;
    const fetchMock = vi.fn(async (request: Request) => {
      capturedRequest = request;
      return jsonResponse({ result: [], limit: 100, returned: 0, truncated: false }, 200);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await server.db("mydb").query({ language: "cypher", command: "MATCH (n) RETURN n", params: { x: 1 } });

    expect(capturedRequest?.method).toBe("POST");
    expect(new URL(capturedRequest!.url).pathname).toBe("/api/v1/query/mydb");
    await expect(capturedRequest!.clone().json()).resolves.toEqual({
      language: "cypher",
      command: "MATCH (n) RETURN n",
      params: { x: 1 },
    });
  });

  it("sends limit in the body when supplied (I11: QueryOptions.limit)", async () => {
    let capturedBody: unknown;
    const fetchMock = vi.fn(async (request: Request) => {
      capturedBody = await request.clone().json();
      return jsonResponse({ result: [], limit: 5, returned: 0, truncated: true }, 200);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await server.db("mydb").query({ language: "sql", command: "SELECT FROM V", limit: 5 });

    expect(capturedBody).toEqual({ language: "sql", command: "SELECT FROM V", limit: 5 });
  });

  it("sends no arcadedb-session-id header outside a transaction", async () => {
    let capturedHeader: string | null = null;
    const fetchMock = vi.fn(async (request: Request) => {
      capturedHeader = request.headers.get("arcadedb-session-id");
      return jsonResponse({ result: [], limit: 100, returned: 0, truncated: false }, 200);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await server.db("mydb").query({ language: "sql", command: "SELECT FROM V" });

    expect(capturedHeader).toBeNull();
  });
});

describe("ArcadeDBDatabase.command", () => {
  it("returns the whole envelope, not just the rows", async () => {
    const fetchMock = vi.fn(async () =>
      jsonResponse({ result: [{ "@rid": "#1:0" }], limit: -1, returned: 1, truncated: false }, 200),
    );
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const envelope = await server.db("mydb").command({ language: "sql", command: "CREATE VERTEX V" });

    expect(envelope).toEqual({ result: [{ "@rid": "#1:0" }], limit: -1, returned: 1, truncated: false });
  });

  it("POSTs to /api/v1/command/{database} with language, command and params in the body", async () => {
    let capturedBody: unknown;
    const fetchMock = vi.fn(async (request: Request) => {
      capturedBody = await request.clone().json();
      return jsonResponse({ result: [], limit: -1, returned: 0, truncated: false }, 200);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await server.db("mydb").command({ language: "sql", command: "CREATE VERTEX V", params: { name: "x" } });

    expect(capturedBody).toEqual({ language: "sql", command: "CREATE VERTEX V", params: { name: "x" } });
  });

  it("sends limit in the body when supplied (issue #151: CommandOptions.limit)", async () => {
    let capturedBody: unknown;
    const fetchMock = vi.fn(async (request: Request) => {
      capturedBody = await request.clone().json();
      return jsonResponse({ result: [], limit: -1, returned: 0, truncated: false }, 200);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await server.db("mydb").command({ language: "sql", command: "SELECT FROM V", limit: -1 });

    expect(capturedBody).toEqual({ language: "sql", command: "SELECT FROM V", limit: -1 });
  });

  it("sends limit inside a transaction too", async () => {
    const bodies: unknown[] = [];
    const fetchMock = vi.fn(async (request: Request) => {
      const path = new URL(request.url).pathname;
      if (path.startsWith("/api/v1/begin/")) return noContent(204, { "arcadedb-session-id": "AS-1" });
      if (path.startsWith("/api/v1/commit/")) return noContent(204);
      bodies.push(await request.clone().json());
      return jsonResponse({ result: [], limit: 50000, returned: 0, truncated: false }, 200);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await server.db("mydb").transaction(async (tx) => {
      await tx.command({ language: "sql", command: "SELECT FROM V", limit: 50000 });
    });

    expect(bodies).toEqual([{ language: "sql", command: "SELECT FROM V", limit: 50000 }]);
  });
});

describe("EXPLAIN / PROFILE plans in the envelope (issue #74)", () => {
  const plan = "+ FETCH FROM TYPE V\n  + FETCH FROM BUCKET 1";
  const planObject = { steps: [{ name: "FetchFromTypeExecutionStep" }] };

  it("query carries explain and explainPlan, with an empty result and returned 0", async () => {
    const fetchMock = vi.fn(async () =>
      jsonResponse({ result: [], limit: 100, returned: 0, truncated: false, explain: plan, explainPlan: planObject }, 200),
    );
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const envelope = await server.db("mydb").query({ language: "sql", command: "EXPLAIN SELECT FROM V" });

    expect(envelope).toStrictEqual({
      result: [],
      limit: 100,
      returned: 0,
      truncated: false,
      explain: plan,
      explainPlan: planObject,
    });
  });

  it("command carries explain and explainPlan too", async () => {
    const fetchMock = vi.fn(async () =>
      jsonResponse({ limit: -1, returned: 0, truncated: false, explain: plan, explainPlan: planObject }, 200),
    );
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const envelope = await server.db("mydb").command({ language: "sql", command: "PROFILE SELECT FROM V" });

    expect(envelope.result).toEqual([]);
    expect(envelope.returned).toBe(0);
    expect(envelope.explain).toBe(plan);
    expect(envelope.explainPlan).toEqual(planObject);
  });

  it("leaves both keys absent - not undefined-valued - when the server sent no plan", async () => {
    const fetchMock = vi.fn(async () =>
      jsonResponse({ result: [{ name: "a" }], limit: 100, returned: 1, truncated: false }, 200),
    );
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const envelope = await server.db("mydb").query({ language: "sql", command: "SELECT FROM V" });

    expect("explain" in envelope).toBe(false);
    expect("explainPlan" in envelope).toBe(false);
    expect(envelope).toStrictEqual({ result: [{ name: "a" }], limit: 100, returned: 1, truncated: false });
  });
});

describe("ArcadeDBDatabase.transaction", () => {
  it("issues begin, then the body's calls, then commit, threading the session id onto every call", async () => {
    const calls: { url: string; sessionHeader: string | null }[] = [];
    const fetchMock = vi.fn(async (request: Request) => {
      const url = new URL(request.url).pathname;
      calls.push({ url, sessionHeader: request.headers.get("arcadedb-session-id") });
      if (url === "/api/v1/begin/mydb") {
        return noContent(204, { "arcadedb-session-id": "sess-123" });
      }
      if (url === "/api/v1/query/mydb") {
        return jsonResponse({ result: [], limit: 100, returned: 0, truncated: false }, 200);
      }
      if (url === "/api/v1/command/mydb") {
        return jsonResponse({ result: [], limit: -1, returned: 0, truncated: false }, 200);
      }
      if (url === "/api/v1/commit/mydb") {
        return noContent();
      }
      throw new Error(`unexpected request to ${url}`);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await server.db("mydb").transaction(async (tx) => {
      await tx.query({ language: "sql", command: "SELECT FROM V" });
      await tx.command({ language: "sql", command: "CREATE VERTEX V" });
    });

    expect(calls.map((c) => c.url)).toEqual([
      "/api/v1/begin/mydb",
      "/api/v1/query/mydb",
      "/api/v1/command/mydb",
      "/api/v1/commit/mydb",
    ]);
    // The session-threading assertion that matters: every call issued through the
    // handle passed to `fn` must carry the session id `begin` returned - including commit
    // itself (M8: a header regression on commit/rollback stayed invisible before this).
    expect(calls[1].sessionHeader).toBe("sess-123");
    expect(calls[2].sessionHeader).toBe("sess-123");
    expect(calls[3].sessionHeader).toBe("sess-123");
  });

  it("returns the body's resolved value", async () => {
    const fetchMock = vi.fn(async (request: Request) => {
      const url = new URL(request.url).pathname;
      if (url === "/api/v1/begin/mydb") return noContent(204, { "arcadedb-session-id": "sess-ret" });
      if (url === "/api/v1/commit/mydb") return noContent();
      throw new Error(`unexpected request to ${url}`);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const result = await server.db("mydb").transaction(async () => "the-answer");

    expect(result).toBe("the-answer");
  });

  it("rolls back, not commits, when the body throws, and re-throws the original error", async () => {
    const calls: { url: string; sessionHeader: string | null }[] = [];
    const fetchMock = vi.fn(async (request: Request) => {
      const url = new URL(request.url).pathname;
      calls.push({ url, sessionHeader: request.headers.get("arcadedb-session-id") });
      if (url === "/api/v1/begin/mydb") return noContent(204, { "arcadedb-session-id": "sess-456" });
      if (url === "/api/v1/rollback/mydb") return noContent();
      throw new Error(`unexpected request to ${url}`);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const boom = new Error("boom from body");
    let caught: unknown;
    try {
      await server.db("mydb").transaction(async () => {
        throw boom;
      });
    } catch (err) {
      caught = err;
    }

    expect(caught).toBe(boom);
    expect(calls.map((c) => c.url)).toEqual(["/api/v1/begin/mydb", "/api/v1/rollback/mydb"]);
    // M8: the rollback call must also carry the session header, not just query/command.
    expect(calls[1].sessionHeader).toBe("sess-456");
  });

  it("rolls back even when the body throws synchronously (not merely a rejected promise)", async () => {
    const calls: string[] = [];
    const fetchMock = vi.fn(async (request: Request) => {
      const url = new URL(request.url).pathname;
      calls.push(url);
      if (url === "/api/v1/begin/mydb") return noContent(204, { "arcadedb-session-id": "sess-789" });
      if (url === "/api/v1/rollback/mydb") return noContent();
      throw new Error(`unexpected request to ${url}`);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const boom = new Error("sync boom");
    let caught: unknown;
    try {
      await server.db("mydb").transaction((): Promise<void> => {
        throw boom;
      });
    } catch (err) {
      caught = err;
    }

    expect(caught).toBe(boom);
    expect(calls).toEqual(["/api/v1/begin/mydb", "/api/v1/rollback/mydb"]);
  });

  it("surfaces a failing commit as ArcadeDBError and issues a best-effort rollback (I3)", async () => {
    const calls: string[] = [];
    const fetchMock = vi.fn(async (request: Request) => {
      const url = new URL(request.url).pathname;
      calls.push(url);
      if (url === "/api/v1/begin/mydb") return noContent(204, { "arcadedb-session-id": "sess-commit-fail" });
      if (url === "/api/v1/commit/mydb") return jsonResponse({ error: "commit failed" }, 500);
      if (url === "/api/v1/rollback/mydb") return noContent();
      throw new Error(`unexpected request to ${url}`);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    let caught: unknown;
    try {
      await server.db("mydb").transaction(async () => "ok");
    } catch (err) {
      caught = err;
    }

    expect(caught).toBeInstanceOf(ArcadeDBError);
    expect((caught as ArcadeDBError).status).toBe(500);
    // I3: a failed commit must not leak the server-side session - a rollback must follow it.
    expect(calls).toEqual(["/api/v1/begin/mydb", "/api/v1/commit/mydb", "/api/v1/rollback/mydb"]);
  });

  it("surfaces the body's own error, not the rollback's, when both the body throws and the rollback fails (I2)", async () => {
    const fetchMock = vi.fn(async (request: Request) => {
      const url = new URL(request.url).pathname;
      if (url === "/api/v1/begin/mydb") return noContent(204, { "arcadedb-session-id": "sess-both-fail" });
      if (url === "/api/v1/rollback/mydb") return jsonResponse({ error: "rollback failed" }, 500);
      throw new Error(`unexpected request to ${url}`);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const boom = new Error("the caller's real failure");
    let caught: unknown;
    try {
      await server.db("mydb").transaction(async () => {
        throw boom;
      });
    } catch (err) {
      caught = err;
    }

    // The BODY's error surfaces, not the rollback's - this is the assertion I2 exists to protect.
    expect(caught).toBe(boom);
    expect((caught as Error).message).toBe("the caller's real failure");
    // The rollback failure is not silently lost either: it is attached as `cause`.
    expect((caught as Error).cause).toBeInstanceOf(ArcadeDBError);
    expect(((caught as Error).cause as ArcadeDBError).status).toBe(500);
    expect(((caught as Error).cause as ArcadeDBError).error).toBe("rollback failed");
  });

  it("surfaces a frozen error as itself, not a TypeError, when both the body throws and the rollback fails", async () => {
    // A frozen Error is non-extensible: `err.cause = rollbackErr` throws
    // `TypeError: Cannot add property cause, object is not extensible` in strict-mode ESM.
    // Libraries that intern sentinel errors freeze them, so this is not a contrived input.
    const fetchMock = vi.fn(async (request: Request) => {
      const url = new URL(request.url).pathname;
      if (url === "/api/v1/begin/mydb") return noContent(204, { "arcadedb-session-id": "sess-frozen" });
      if (url === "/api/v1/rollback/mydb") return jsonResponse({ error: "rollback failed" }, 500);
      throw new Error(`unexpected request to ${url}`);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const boom = Object.freeze(new Error("frozen sentinel failure"));
    let caught: unknown;
    try {
      await server.db("mydb").transaction(async () => {
        throw boom;
      });
    } catch (err) {
      caught = err;
    }

    // The frozen error itself surfaces - not a TypeError from the failed `cause` assignment.
    expect(caught).toBe(boom);
    expect((caught as Error).message).toBe("frozen sentinel failure");
    expect((caught as Error).cause).toBeUndefined();
  });

  it("does not overwrite a caller-set cause when the rollback also fails", async () => {
    const fetchMock = vi.fn(async (request: Request) => {
      const url = new URL(request.url).pathname;
      if (url === "/api/v1/begin/mydb") return noContent(204, { "arcadedb-session-id": "sess-cause" });
      if (url === "/api/v1/rollback/mydb") return jsonResponse({ error: "rollback failed" }, 500);
      throw new Error(`unexpected request to ${url}`);
    });
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const originalCause = new Error("the caller's own causal chain");
    const boom = new Error("the caller's real failure", { cause: originalCause });
    let caught: unknown;
    try {
      await server.db("mydb").transaction(async () => {
        throw boom;
      });
    } catch (err) {
      caught = err;
    }

    // The caller's own `cause` survives - it is not replaced by the rollback's error.
    expect(caught).toBe(boom);
    expect((caught as Error).cause).toBe(originalCause);
  });
});

describe("the 200 response union (ArcadeData/arcadedb#7306)", () => {
  it("returns the buffered envelope unchanged when the server answers application/json", async () => {
    const fetchMock = vi.fn(async () =>
      jsonResponse({ result: [{ name: "a" }], limit: 100, returned: 1, truncated: false }, 200),
    );
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const envelope = await server.db("mydb").query({ language: "sql", command: "SELECT FROM V" });

    expect(envelope).toEqual({ result: [{ name: "a" }], limit: 100, returned: 1, truncated: false });
  });

  it("throws rather than returning an empty envelope when a 200 carries an ndjson event", async () => {
    // `query()` never sends `Accept: application/x-ndjson` - `queryStream()` (test/stream.test.ts)
    // does, and decodes this same shape itself without going through `asQueryResponse` at all. So
    // this shape is unreachable for THIS call, not for the client as a whole; the point of the
    // assertion is that a buffered caller learns about a mismatch instead of silently receiving
    // `{ result: [], limit: -1, returned: 0, truncated: false }`.
    const fetchMock = vi.fn(async () => jsonResponse({ record: { name: "a" } }, 200));
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await expect(server.db("mydb").query({ language: "sql", command: "SELECT FROM V" })).rejects.toThrow(
      ArcadeDBError,
    );
  });

  it("throws on an ndjson stats trailer reaching command()", async () => {
    const fetchMock = vi.fn(async () =>
      jsonResponse({ stats: { limit: 100, returned: 1, truncated: false } }, 200),
    );
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await expect(
      server.db("mydb").command({ language: "sql", command: "UPDATE V SET x = 1" }),
    ).rejects.toThrow(ArcadeDBError);
  });

  it("treats an empty 200 body as the buffered envelope, not as an ndjson event", async () => {
    // Every field of QueryResponse is optional and every field of
    // NdJsonQueryEvent is too, so `{}` satisfies both. It is the encoding this
    // client asked for that breaks the tie.
    const fetchMock = vi.fn(async () => jsonResponse({}, 200));
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    const envelope = await server.db("mydb").query({ language: "sql", command: "SELECT FROM V" });

    expect(envelope).toEqual({ result: [], limit: -1, returned: 0, truncated: false });
  });
});

describe("retryAfter / commitIndex on a buffered failure (issue #117)", () => {
  const BACKOFF = { "Retry-After": "5", "X-ArcadeDB-Commit-Index": "42" };

  it("query's ArcadeDBError carries both, read from the response headers", async () => {
    const fetchMock = vi.fn(async () => jsonResponse({ error: "not ready" }, 503, BACKOFF));
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await expect(server.db("mydb").query({ language: "sql", command: "SELECT FROM V" })).rejects.toMatchObject({
      status: 503,
      retryAfter: 5,
      commitIndex: 42,
    });
  });

  it("command's ArcadeDBError carries both", async () => {
    const fetchMock = vi.fn(async () =>
      jsonResponse({ error: "still in flight", exception: "RequestStillInFlightException" }, 409, BACKOFF),
    );
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await expect(server.db("mydb").command({ language: "sql", command: "CREATE VERTEX V" })).rejects.toMatchObject({
      status: 409,
      exception: "RequestStillInFlightException",
      retryAfter: 5,
      commitIndex: 42,
    });
  });

  it("a failed transaction begin carries both", async () => {
    const fetchMock = vi.fn(async () => jsonResponse({ error: "not ready" }, 503, BACKOFF));
    const server = createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch });

    await expect(server.db("mydb").transaction(async () => undefined)).rejects.toMatchObject({
      status: 503,
      retryAfter: 5,
      commitIndex: 42,
    });
  });
});

describe("queryTag: the X-ArcadeDB-Query-Tag request header (issue #117)", () => {
  function recordingClient(): { server: ReturnType<typeof createClient>; requests: Request[] } {
    const requests: Request[] = [];
    const fetchMock = vi.fn(async (request: Request) => {
      requests.push(request);
      const url = new URL(request.url).pathname;
      if (url.startsWith("/api/v1/begin/")) return noContent(204, { "arcadedb-session-id": "sess-1" });
      if (url.startsWith("/api/v1/commit/") || url.startsWith("/api/v1/rollback/")) return noContent();
      return jsonResponse({ result: [], limit: -1, returned: 0, truncated: false }, 200);
    });
    return {
      server: createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch }),
      requests,
    };
  }

  it("query sends it as a header, and never in the body", async () => {
    const { server, requests } = recordingClient();

    await server.db("mydb").query({ language: "sql", command: "SELECT FROM V", queryTag: "nightly-report" });

    expect(requests[0].headers.get("X-ArcadeDB-Query-Tag")).toBe("nightly-report");
    await expect(requests[0].clone().json()).resolves.toEqual({ language: "sql", command: "SELECT FROM V" });
  });

  it("command sends it as a header", async () => {
    const { server, requests } = recordingClient();

    await server.db("mydb").command({ language: "sql", command: "CREATE VERTEX V", queryTag: "import-42" });

    expect(requests[0].headers.get("X-ArcadeDB-Query-Tag")).toBe("import-42");
    await expect(requests[0].clone().json()).resolves.toEqual({ language: "sql", command: "CREATE VERTEX V" });
  });

  it("is not sent when absent or empty", async () => {
    const { server, requests } = recordingClient();

    await server.db("mydb").query({ language: "sql", command: "SELECT FROM V" });
    await server.db("mydb").query({ language: "sql", command: "SELECT FROM V", queryTag: "" });

    expect(requests[0].headers.has("X-ArcadeDB-Query-Tag")).toBe(false);
    expect(requests[1].headers.has("X-ArcadeDB-Query-Tag")).toBe(false);
  });

  it("transaction sends it on the begin request only, leaving the statements to inherit it server-side", async () => {
    const { server, requests } = recordingClient();

    await server.db("mydb").transaction(
      async (tx) => {
        await tx.query({ language: "sql", command: "SELECT FROM V" });
      },
      { queryTag: "tx-label" },
    );

    const tags = requests.map((r) => [new URL(r.url).pathname, r.headers.get("X-ArcadeDB-Query-Tag")]);
    expect(tags).toEqual([
      ["/api/v1/begin/mydb", "tx-label"],
      ["/api/v1/query/mydb", null],
      ["/api/v1/commit/mydb", null],
    ]);
  });

  it("a statement inside a transaction still sends its own tag", async () => {
    const { server, requests } = recordingClient();

    await server.db("mydb").transaction(
      async (tx) => {
        await tx.command({ language: "sql", command: "CREATE VERTEX V", queryTag: "own-label" });
      },
      { queryTag: "tx-label" },
    );

    expect(requests[1].headers.get("X-ArcadeDB-Query-Tag")).toBe("own-label");
    expect(requests[1].headers.get("arcadedb-session-id")).toBe("sess-1");
  });
});

describe("transaction isolationLevel (issue #152)", () => {
  function recordingClient(): { server: ReturnType<typeof createClient>; requests: Request[] } {
    const requests: Request[] = [];
    const fetchMock = vi.fn(async (request: Request) => {
      requests.push(request);
      const url = new URL(request.url).pathname;
      if (url.startsWith("/api/v1/begin/")) return noContent(204, { "arcadedb-session-id": "sess-1" });
      if (url.startsWith("/api/v1/commit/") || url.startsWith("/api/v1/rollback/")) return noContent();
      return jsonResponse({ result: [], limit: -1, returned: 0, truncated: false }, 200);
    });
    return {
      server: createClient({ baseUrl: "https://example.com", fetch: fetchMock as unknown as typeof fetch }),
      requests,
    };
  }

  it("sends it in the begin request's body, and only there", async () => {
    const { server, requests } = recordingClient();

    await server.db("mydb").transaction(
      async (tx) => {
        await tx.query({ language: "sql", command: "SELECT FROM V" });
      },
      { isolationLevel: "REPEATABLE_READ" },
    );

    expect(new URL(requests[0].url).pathname).toBe("/api/v1/begin/mydb");
    await expect(requests[0].clone().json()).resolves.toEqual({ isolationLevel: "REPEATABLE_READ" });
    await expect(requests[1].clone().json()).resolves.toEqual({ language: "sql", command: "SELECT FROM V" });
  });

  it("sends an empty level as a level, for the server to refuse, never as a bare body", async () => {
    const { server, requests } = recordingClient();

    await server.db("mydb").transaction(async () => undefined, { isolationLevel: "" as IsolationLevel });

    await expect(requests[0].clone().json()).resolves.toEqual({ isolationLevel: "" });
  });

  it("sends no begin body when absent, so the server uses the database's default", async () => {
    const { server, requests } = recordingClient();

    await server.db("mydb").transaction(async () => undefined);

    expect(new URL(requests[0].url).pathname).toBe("/api/v1/begin/mydb");
    await expect(requests[0].clone().text()).resolves.toBe("");
  });
});
