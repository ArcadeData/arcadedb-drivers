# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Scope: the TypeScript workspace. See the repository root `CLAUDE.md` for the contract pipeline,
the drift gate, and the release workflows that govern this directory.

## Commands

Run everything from `typescript/`.

```bash
npm ci                     # install (Node >= 20)
npm run generate           # regenerate both clients from contracts/ (http + grpc)
npm run typecheck          # tsc --build across the project references
npm run lint               # eslint
npm test                   # vitest run — unit tests only, offline, no Docker
npm run e2e                # vitest against a real ArcadeDB container (Docker required, Node >= 22.22)

npx vitest run packages/driver/test/data.test.ts          # a single test file
npx vitest run -t "rolls back"                            # a single test by name
npx vitest run --config e2e/vitest.config.ts e2e/grpc.test.ts   # a single e2e file
```

`vitest.config.ts` excludes `e2e/**` so `npm test` never pulls a container; the e2e suite has its
own config with 60s test / 90s hook timeouts. Both e2e suites pin `arcadedata/arcadedb:27.1.1-SNAPSHOT` and
honour `ARCADEDB_DOCKER_IMAGE` to override it (the smoke job in `ArcadeData/arcadedb` sets it to
the image built from the server commit under review). The gRPC suite must start the server with
`-Darcadedb.server.plugins=GRPC:...` — the plugin is off by default — and the root password must
be at least 8 characters or the server refuses to start, with a closed port 50051 as the only
symptom.

Packages build via `prepack` (`tsc --build`), which is what puts `dist/` in the tarball. There is
no separate `build` script.

## Generation

- `generate:http` — `openapi-typescript` over the path printed by
  `../scripts/resolve-openapi-contract.sh` → `packages/driver/src/generated/schema.ts`.
- `generate:grpc` — `buf generate --template buf.gen.yaml ..` (the module is the **root**
  `buf.yaml`) → `packages/driver-grpc/src/gen/arcadedb-server-<version>_pb.ts`.

The gRPC output filename embeds the contract version, so a contract bump creates a *new* file
beside the old one rather than modifying it. `src/index.ts` imports that version-stamped path
directly; `scripts/adopt-contract-version.sh` at the repo root is what rewrites the import and
deletes the retired module. Never hand-edit `src/generated/` or `src/gen/` — both are excluded
from eslint and both are checked by CI's drift gate.

## Two packages, deliberately different

`packages/driver` (`@arcadedb/driver`, HTTP) and `packages/driver-grpc` (`@arcadedb/driver-grpc`,
gRPC) share one toolchain and one CI job but are independent npm packages. Both are ESM-only,
Node >= 20, and record the server release they were generated against in
`package.json`'s `arcadedb.serverVersion`.

Their asymmetries are intentional and documented in each package's README:

- **Errors.** The HTTP facade throws `ArcadeDBError`; `server.raw` (openapi-fetch) never throws
  and returns `{ data, error }`. The gRPC client throws Connect's `ConnectError`. Do not
  "harmonise" these — translating one transport's error into the other's shape drops information.
- **Browser support.** The HTTP client works in a browser; the gRPC client cannot and will not
  until the server grows a gRPC-Web or Connect handler.
- **Admin service.** The gRPC package exposes `ArcadeDbAdminService` as the bare generated stub
  `rawAdmin` and deliberately wraps none of its 46 RPCs (44 of them authenticate from a
  `credentials` field inside the request message, not from metadata, so this package's `auth`
  option does nothing for them). Because those credentials are in the body rather than in
  interceptor metadata, reading `rawAdmin` throws over a non-TLS `baseUrl` unless `insecure: true`
  was passed — a guard that fires on access, not at `createClient`.

## HTTP client structure

`src/index.ts` holds `ArcadeDBServer` / `ArcadeDBDatabase` and the `db.ts` / `db.grafana` /
`db.promql` / `db.vector` namespaces; `src/facade/*.ts` holds the per-area request functions;
`src/internal/unwrap.ts` is the single bridge from openapi-fetch's `{ data, error }` to the
throwing facade. `unwrap` lives in `internal/` rather than being re-exported from `index.ts`
specifically to break the `index.ts` ↔ `facade/*.ts` import cycle.

`POST /api/v1/batch/{database}` is wrapped by hand in `src/facade/batch.ts`: the contract
schematizes one *line* of the payload (`BatchLine`, a union over `BatchVertexLine` and
`BatchEdgeLine`) but not the newline-delimited body that is actually sent, so openapi-typescript
types the request body as a single line object. `batchLoad` therefore rides the generated client
with a per-request `bodySerializer` override rather than a second transport, and
`src/internal/batch-rows.ts` owns the line format - which the contract now documents too, matching
this client field for field (ArcadeData/arcadedb#7570).

All four namespaces, and `db.insertSession()`, load their implementation with a **dynamic
`import()`**. That is a tree-shaking contract, not a style choice: `test/treeshake.test.ts` bundles
a data-plane-only entry with esbuild `splitting` and asserts all four route markers - time-series,
Grafana, PromQL and vector-search - and the insert session's `batchAck` marker are absent. Converting one of those to a static import silently breaks that
guarantee — and the test.

`src/facade/admin.ts` (issue #122) holds the server-administration calls behind
`ArcadeDBServer`'s `serverCommand`, `createDatabase`/`dropDatabase` and the user and group
methods. Since #123 it is loaded with a dynamic `import()`, like `facade/session.ts`, to keep the
eager chunk under `test/treeshake.test.ts`'s ceiling; the test has no marker for it, only the size
check. `POST /api/v1/server` goes through `raw.POST` like any other call; no bypass is needed here
because `openapi-fetch` does not validate, but the 200 body is typed `QueryResponse` while an
administrative command answers `{"result": "ok"}`, so `serverCommand` returns it as
`Record<string, unknown>` instead. A duplicate user is 409 (403 before ArcadeData/arcadedb#10076)
and so is a duplicate database (400 before ArcadeData/arcadedb#10079); `e2e/admin.test.ts` pins
both.

`src/facade/session.ts` (issue #123) holds `login`, `logout`, `listSessions` and the API-token
calls, the Go client's design carried over. It is loaded with a **dynamic `import()`**, and so,
since then, is `admin.ts`, because `test/treeshake.test.ts`'s 20,000-byte ceiling is close. The
eager chunk measured 18,346 bytes before #123, 21,415 with `session.ts` imported statically, 19,907
with it lazy and 19,126 with `admin.ts` lazy too; the "~11KB today" in that test's comment is stale,
and the growth since then is not one module that a lazy import could take back. `facade/running.ts`
(issue #124: `listQueries`, `terminateQuery`, `terminateQueriesByTag`, `listTransactions`,
`terminateTransaction` and `db.progress`) is lazy too, and its six methods share one module-level
`loadRunning` loader rather than an `import()` each, which saved 175 of the 670 bytes they cost: the
eager chunk measured 19,255 bytes before #124 and 19,750 after, and 19,814 once `transaction`'s
`isolationLevel` body landed (#152), which is why that option is not checked client-side. #200's
per-call `signal`/`timeoutMs` (`callSignal` in `internal/request-body.ts`) fit only once the session
and admin methods got the same shared loaders, `loadSession` and `loadAdmin`, saving 349 bytes: the
chunk is 19,950 bytes with both. `callSignal` costs more than `AbortSignal.timeout`/`AbortSignal.any`
would, on purpose: `AbortSignal.any` needs Node 20.3, and `engines` allows any Node 20; and each
call site releases the timer and listener in a `finally` once the call settles. Only about 50 bytes
of headroom remain and there is no shared loader left to convert,
so the next addition that does not fit will have to make room another way; raising the ceiling
instead weakens what the test guards.
`NotSessionTokenError` and `isQueryTerminated` live in `errors.ts` so exporting them does not pull
`session.ts` or `running.ts` in. Three calls refuse locally, unsent: `logout` unless the
`auth` middleware presents `Bearer AU-...` (read with `internal/authorization.ts`, the probe the
insert session uses; the server answers 204 to a Basic or API-token logout and invalidates nothing),
`deleteAPIToken` for anything but 64 lowercase hex characters (the error never repeats the
argument), and `createAPIToken` for an `expiresAt` at or before the epoch, which the server would
read as "never". `loginAs` and `withToken` build a **new** client through `createClient` from the
options `ArcadeDBServer` now keeps (a third constructor argument, which `db()` also uses as the
insert session's context, so `createClient` no longer passes that separately): a per-call
`Authorization` would lose to the `auth` middleware, which sets the header after the call's own are
applied. The statuses pinned by `e2e/session.test.ts` are Go's: wrong Basic credentials 401 (403
before ArcadeData/arcadedb#10109), a duplicate API-token name 409, an unknown hash 404.

`src/facade/insert-session.ts` is the `/ws` duplex insert session. It has **no WebSocket
dependency**: it uses the global `WebSocket` (Node 22+) or a class injected through
`createClient({ WebSocket })` / `insertSession({ WebSocket })` (the `ws` package on Node 20), and
reads the `Authorization` header out of the client's `auth` middleware by running it on a throwaway
request, because the browser `WebSocket` cannot send one. Its unit tests (`test/insert-session.test.ts`)
run against an in-process fake socket; `e2e/insert-session.test.ts` mirrors the Java client's
`Issue7403RemoteInsertSessionIT`. Errors are `ArcadeDBError` with `status: 0`.

Transactions thread a session id: `transaction()` begins one, constructs a second
`ArcadeDBDatabase` carrying `sessionId`, and every call through *that* handle sends
`arcadedb-session-id`. The commit/rollback error contract (the callback's error always wins; a
failed rollback is attached as `cause` only when `cause` is unset; a failed commit still issues a
best-effort rollback) is spelled out in the doc comment on `transaction` — preserve it.

## gRPC client structure

`src/index.ts` builds the Connect transport and composes `raw` (the generated client) with three
wrappers: `streamQuery` (`src/stream.ts`), `insertStream` (`src/stream.ts`), and `transaction`
(`src/transaction.ts`). Everything else is reached through `raw`.

Points to preserve when editing:

- `createClient` refuses `passwordAuth` over a non-TLS `baseUrl` unless `insecure: true`. The
  check is `protocol !== "https:"`, not `=== "http:"`, because `new URL("localhost:50051")` parses
  with protocol `"localhost:"`.
- `insertStream` owns only the envelope bookkeeping — one stable `session_id`, `chunk_seq` from 1,
  `database` on the first chunk, `last` on the final one — and nothing else. The caller's `options` goes out
  unchanged: it does not mirror `database` into `options.database`. Clients up to 0.2.0 did, to
  work around `ArcadeData/arcadedb#6597` (servers before 26.9.1 read only
  `InsertOptions.database` and report `inserted: 0` as a successful call); every supported server
  carries the fix, so the mirror was retired in 0.3.0. Do not reintroduce it. An empty `chunks`
  iterable is valid, not an error.
- `transport` (#200) passes `createGrpcTransport` options through, minus `baseUrl` and
  `sessionManager`, which are dropped at run time as well as by the type: a session manager
  carries its own authority, so it could route calls away from the `baseUrl` the TLS guards
  checked. Caller `interceptors` go **before** `auth`, so `auth` runs innermost and a caller's
  interceptor never sees or strips the credentials.
- `streamQuery` flattens batches into rows and hands a batch's facets to `onFacets`, nothing else;
  `retrievalMode` and `batchSize` stay the caller's choice.
- `TransactionHandle.insertStream` is the client's own `insertStream` wrapped in the handle's
  `bound` override, so it replaces `database` and `transaction` like every other handle method and
  reuses the envelope logic rather than duplicating it. It joins the transaction only on 26.9.1 and
  later: earlier servers ignored `InsertChunk.transaction` and committed the rows on their own
  (`ArcadeData/arcadedb#6607`). `bulkInsert` and `graphBatchLoad` stay `raw`-only, deliberately.

## Lint configuration

Type-checked linting (`recommendedTypeChecked`) is scoped to `packages/*/src/**` only — both
packages' `tsconfig.json` include `src` alone, and test/e2e files deliberately do things that trip
type-aware rules. The rule that matters here is `no-floating-promises`: these libraries are mostly
promise plumbing, and a dropped `await` is the central hazard.
