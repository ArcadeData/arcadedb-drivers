import { randomUUID } from "node:crypto";
import type { CallOptions, Client } from "@connectrpc/connect";
import type { MessageInitShape, MessageShape } from "@bufbuild/protobuf";
import type { ArcadeDbService, TimeSeriesPoint, TimeSeriesPrecision } from "./gen/arcadedb-server-27.1.1-SNAPSHOT_pb.js";
import {
  DatabaseCredentialsSchema,
  GrpcRecordSchema,
  InsertChunkSchema,
  InsertOptionsSchema,
  InsertSummarySchema,
  QueryResultSchema,
  StreamQueryRequestSchema,
  TimeSeriesQueryRequestSchema,
  TimeSeriesQueryResultSchema,
  TimeSeriesWriteChunkSchema,
  TimeSeriesWriteSummarySchema,
  TransactionContextSchema,
} from "./gen/arcadedb-server-27.1.1-SNAPSHOT_pb.js";

/** The generated Connect client for `com.arcadedb.grpc.ArcadeDbService`. */
type RawClient = Client<typeof ArcadeDbService>;

type GrpcRecordInit = MessageInitShape<typeof GrpcRecordSchema>;
type QueryResult = MessageShape<typeof QueryResultSchema>;
type Facets = NonNullable<QueryResult["facets"]>;
type InsertSummary = MessageShape<typeof InsertSummarySchema>;
type InsertChunkInit = MessageInitShape<typeof InsertChunkSchema>;
type TimeSeriesWriteChunkInit = MessageInitShape<typeof TimeSeriesWriteChunkSchema>;
type TimeSeriesWriteSummary = MessageShape<typeof TimeSeriesWriteSummarySchema>;
type TimeSeriesQueryResult = MessageShape<typeof TimeSeriesQueryResultSchema>;

/**
 * `StreamQuery` request. `retrievalMode` (CURSOR / MATERIALIZE_ALL / PAGED) and `batchSize`
 * pass through to the server unchanged - this wrapper never picks a default for the caller,
 * since the three retrieval modes have materially different memory and consistency behaviour
 * that only the caller can judge.
 */
export type StreamQueryRequestInit = MessageInitShape<typeof StreamQueryRequestSchema>;

/** Call options of `streamQuery`: Connect's `CallOptions` plus `onFacets`. */
export type StreamQueryCallOptions = CallOptions & {
  /**
   * Receives the facets of a `SELECT ... FACETS` query. They travel on the terminal batch, not on
   * a row: the server sends them on the terminal batch, so this fires after the last row. Not
   * called for other queries.
   */
  onFacets?: (facets: Facets) => void;
};

/**
 * Wraps `ArcadeDbService.StreamQuery` (server-streaming): iterates the server's stream of
 * `QueryResult` batches and yields each `GrpcRecord` row individually, flattening the batching
 * the wire protocol uses. Thin by design - no batch-size or retrieval-mode defaulting happens
 * here, both pass through to the server as given.
 */
export function createStreamQuery(raw: Pick<RawClient, "streamQuery">) {
  return async function* streamQuery(
    request: StreamQueryRequestInit,
    options?: StreamQueryCallOptions,
  ): AsyncGenerator<QueryResult["records"][number], void, undefined> {
    const { onFacets, ...callOptions } = options ?? {};
    for await (const result of raw.streamQuery(request, options ? callOptions : undefined)) {
      yield* result.records;
      if (result.facets) onFacets?.(result.facets);
    }
  };
}

/**
 * `TimeSeriesQuery` request. Like {@link StreamQueryRequestInit}, no field is defaulted or
 * reshaped here either - `limit`, `batchSize`, `aggregation`, `tags` and the rest pass straight
 * through, including their server-side enforcement: an unknown tag name in `tags` and a `limit`
 * above `arcadedb.server.grpcTimeSeriesMaxResultRows` are both refused by the server, not by this
 * package - see the README's "Time series" section.
 */
export type TimeSeriesQueryRequestInit = MessageInitShape<typeof TimeSeriesQueryRequestSchema>;

/**
 * Wraps `ArcadeDbService.TimeSeriesQuery` (server-streaming): yields each `TimeSeriesQueryResult`
 * message the server sends, in order, unflattened. This is deliberately thinner than
 * {@link createStreamQuery}, which flattens `QueryResult` batches into individual rows -
 * `TimeSeriesQueryResult` cannot be flattened the same way, because `truncated` and `last` are
 * carried per-message (only meaningful on the message where `last` is true) and a raw answer's
 * `rows` versus an aggregated answer's `buckets` are shaped differently. Flattening either away
 * would throw away information a caller needs to tell "the stream ended" from "the stream ended
 * early because of `limit`".
 */
export function createTimeSeriesQuery(raw: Pick<RawClient, "timeSeriesQuery">) {
  return async function* timeSeriesQuery(
    request: TimeSeriesQueryRequestInit,
    options?: CallOptions,
  ): AsyncGenerator<TimeSeriesQueryResult, void, undefined> {
    yield* raw.timeSeriesQuery(request, options);
  };
}

/**
 * `InsertStream` request. `chunks` is the sequence of row batches the caller wants to send -
 * each element becomes exactly one wire `InsertChunk`. This wrapper owns the envelope
 * bookkeeping around those batches (`session_id`, `chunk_seq`, first-chunk-only `database`,
 * final-chunk `last`); it does not decide how rows are batched, that's the caller's call.
 */
export interface InsertStreamRequest {
  /**
   * Sent on the first chunk only, per the `.proto` contract (`InsertChunk.database` is documented
   * REQUIRED there on the first chunk). It is not copied into `options.database`: `options` goes
   * out exactly as the caller gave it.
   *
   * Servers before 26.9.1 never read `InsertChunk.database` at all
   * ([ArcadeData/arcadedb#6597](https://github.com/ArcadeData/arcadedb/issues/6597), fixed in
   * `7ccade7348`, released in 26.9.1) - they read only `InsertOptions.database`, and with it empty
   * they report the rows as `received` with `inserted: 0` as a successful call. Those servers are
   * outside this package's compatibility table. Clients up to 0.2.0 mirrored this field into
   * `options.database` to work around that; the mirror was retired in 0.3.0.
   */
  database: string;
  credentials?: MessageInitShape<typeof DatabaseCredentialsSchema>;
  options?: MessageInitShape<typeof InsertOptionsSchema>;
  transaction?: MessageInitShape<typeof TransactionContextSchema>;
  /** One element per wire chunk. */
  chunks: AsyncIterable<GrpcRecordInit[]>;
}

/**
 * Wraps `ArcadeDbService.InsertStream` (client-streaming): turns `request.chunks` into the
 * `AsyncIterable<InsertChunk>` the generated client expects, adding the envelope bookkeeping a
 * caller would otherwise have to hand-roll:
 * - one `session_id` (a fresh UUID), stable for the whole stream
 * - `chunk_seq` starting at 1 and incrementing by 1
 * - `database` set on the first chunk only, per the `.proto` contract (see
 *   {@link InsertStreamRequest.database}); the caller's `options` is passed through unchanged on
 *   every chunk
 * - `last: true` on the final chunk only
 *
 * An empty `request.chunks` sends a single chunk with zero rows and `last: true`, rather than
 * throwing - see the comment in {@link envelopeChunks} for why.
 *
 * Awaits and returns the server's single `InsertSummary` response.
 */
export function createInsertStream(raw: Pick<RawClient, "insertStream">) {
  return function insertStream(request: InsertStreamRequest, options?: CallOptions): Promise<InsertSummary> {
    return raw.insertStream(envelopeChunks(request, randomUUID()), options);
  };
}

async function* envelopeChunks(request: InsertStreamRequest, sessionId: string): AsyncGenerator<InsertChunkInit> {
  const iterator = request.chunks[Symbol.asyncIterator]();

  // The iterator is pulled manually below (not via `for await...of`), so its finalization is not
  // automatic: if this generator is abandoned early - the RPC call it feeds aborts mid-stream, or
  // the caller of `insertStream` itself stops consuming - nothing would otherwise call
  // `iterator.return()` on the caller's own async iterable, and any `finally` block the caller
  // wrote around it (closing a file handle, a DB cursor) would never run. Wrapping the whole body
  // in try/finally makes that cleanup happen on every exit path, not just normal completion.
  try {
    let current = await iterator.next();
    if (current.done === true) {
      // An empty stream is a legitimate outcome, not an error - a filter that matched nothing
      // produces one. `@arcadedb/driver`'s README establishes the same principle for `truncated`:
      // do not turn a legitimate outcome into an exception, and do not invent a result the server
      // did not give you. Empirically verified against a real server (task 6 of the M1B plan): a
      // single chunk with zero rows and `last: true` is accepted cleanly, in under 100ms, and
      // returns an all-zero `InsertSummary` - so this sends exactly that chunk and hands back
      // whatever summary the server gives back, rather than throwing.
      yield {
        database: request.database,
        credentials: request.credentials,
        options: request.options,
        transaction: request.transaction,
        sessionId,
        chunkSeq: 1n,
        rows: [],
        last: true,
      };
      return;
    }

    let chunkSeq = 1n;
    for (;;) {
      const next = await iterator.next();
      const isLast = next.done === true;
      const isFirst = chunkSeq === 1n;

      yield {
        ...(isFirst ? { database: request.database } : {}),
        credentials: request.credentials,
        options: request.options,
        transaction: request.transaction,
        sessionId,
        chunkSeq,
        rows: current.value,
        last: isLast,
      };

      if (isLast) return;
      current = next;
      chunkSeq += 1n;
    }
  } finally {
    await iterator.return?.();
  }
}

/**
 * `TimeSeriesWriteStream` request. `chunks` is the sequence of point batches the caller wants to
 * send - each element becomes exactly one wire `TimeSeriesWriteChunk`. Unlike
 * {@link InsertStreamRequest}, there is no session/sequence/last envelope for this wrapper to own:
 * `TimeSeriesWriteChunk` declares only `database`, `credentials`, `type` and `precision` alongside
 * its `points`, with no `session_id`, `chunk_seq` or `last` field on the message at all, so those
 * four are simply repeated on every chunk (see {@link createTimeSeriesWriteStream}).
 *
 * `precision` is REQUIRED here, deliberately - the one place this wrapper diverges from "pass
 * everything through unchanged". `TimeSeriesPrecision`'s proto3 zero value is
 * `TS_PRECISION_MILLISECONDS` (0), and the wire cannot distinguish "the caller omitted precision"
 * from "the caller explicitly chose milliseconds". The HTTP `/ts/{database}/write` endpoint speaks
 * InfluxDB Line Protocol, whose omitted-precision default is NANOSECONDS - a factor of 10^6 away.
 * A caller porting a working HTTP ingest to gRPC who drops this field would have every timestamp
 * misread by that factor, silently, with no error on either side. Requiring the field on this
 * wrapper's TypeScript type removes that failure mode by construction rather than documenting
 * around it.
 */
export interface TimeSeriesWriteStreamRequest {
  database: string;
  credentials?: MessageInitShape<typeof DatabaseCredentialsSchema>;
  /**
   * Default measurement for points that do not name one. Stream-wide, and that is narrower than
   * the wire field: the `.proto` documents `TimeSeriesWriteChunk.type` as the default for points
   * in *that* chunk, so a stream may switch measurement between chunks. This wrapper takes one
   * `type` and sets it on every chunk, so it does not expose that per-chunk capability - a caller
   * who needs to mix measurements sets `type` on each `TimeSeriesPoint` instead, which still
   * works.
   */
  type: string;
  /** REQUIRED - see the interface doc comment above for why. */
  precision: TimeSeriesPrecision;
  /** One element per wire chunk. */
  chunks: AsyncIterable<TimeSeriesPoint[]>;
}

/**
 * Wraps `ArcadeDbService.TimeSeriesWriteStream` (client-streaming): turns `request.chunks` into
 * the `AsyncIterable<TimeSeriesWriteChunk>` the generated client expects, setting `database`,
 * `credentials`, `type` and `precision` on EVERY chunk rather than only on the first one the way
 * {@link envelopeChunks} sends `database` for `InsertStream` (D-M6-4). `TimeSeriesWriteChunk`
 * carries none of `InsertChunk`'s session/sequence/last fields, so there is no envelope here whose
 * first chunk could be special. Nor was it ever shown to share
 * [ArcadeData/arcadedb#6597](https://github.com/ArcadeData/arcadedb/issues/6597), the
 * `InsertStream`/`InsertContext` bug (fixed in 26.9.1) that once made `InsertStream` ignore a
 * chunk-level `database`, so nothing here works around it.
 *
 * Repeating the envelope on every chunk is a deliberate SIMPLIFICATION, not something the `.proto`
 * asks for - an earlier version of this comment claimed the contract required it, and the contract
 * says the opposite. `TimeSeriesWriteChunk.database` is documented there as "REQUIRED on the first
 * chunk; ignored on later ones (the server caches the first chunk's database)", so a
 * first-chunk-only semantic *does* exist on this RPC. Sending `database` again on later chunks is
 * harmless precisely because the server throws those copies away, and it spares this wrapper a
 * first-chunk special case it has no other reason to carry. The repetition does cost one thing:
 * the contract documents `type` as a per-CHUNK default and advertises switching measurement
 * between chunks, and a single stream-wide `type` cannot express that - see
 * {@link TimeSeriesWriteStreamRequest.type}.
 *
 * An empty `request.chunks` sends zero wire chunks and awaits whatever `TimeSeriesWriteSummary` the
 * server returns for a stream that carried none, rather than throwing - the same "an empty input is
 * a legitimate outcome" principle {@link createInsertStream} documents for `InsertStream`, without
 * that wrapper's single-empty-chunk special case: there is no first-chunk-only field here (no
 * `database`-on-chunk-1-only rule) that would otherwise go unset on an all-empty stream.
 *
 * Returns the server's `TimeSeriesWriteSummary` whole (D-M6-3): `received`, `written`, `dropped`,
 * `unknownTypes`, `nonTimeSeriesTypes`, `unavailableTypes`, `undeclaredKeys` and `executionTimeMs` all survive
 * unchanged. A write is NOT atomic - each measurement's batch commits its own shard transaction as
 * it is appended - so a SUCCESSFUL call can still report `written < received`. A caller who checks
 * only that the returned promise resolved has not checked that its data landed; this wrapper never
 * reduces the summary to a boolean or a count.
 */
export function createTimeSeriesWriteStream(raw: Pick<RawClient, "timeSeriesWriteStream">) {
  return function timeSeriesWriteStream(
    request: TimeSeriesWriteStreamRequest,
    options?: CallOptions,
  ): Promise<TimeSeriesWriteSummary> {
    return raw.timeSeriesWriteStream(timeSeriesWriteChunks(request), options);
  };
}

async function* timeSeriesWriteChunks(request: TimeSeriesWriteStreamRequest): AsyncGenerator<TimeSeriesWriteChunkInit> {
  // No try/finally around this loop, unlike {@link envelopeChunks} above, and the difference is
  // deliberate rather than an oversight. `envelopeChunks` pulls its iterator by hand to compute
  // the one-element lookahead its `last` flag needs, so nothing finalizes the caller's iterable
  // for it and the explicit `finally` is what calls `iterator.return()` on an early abort. There
  // is no `last` flag here, so a plain `for await...of` suffices - and its IteratorClose semantics
  // already close the iterator on every abrupt completion, break, throw or early return included.
  // (The Python twin is the mirror image of this: a plain `for` never closes what it consumes, so
  // `_time_series_chunks_inner` there needs the explicit try/finally this one does not.)
  for await (const points of request.chunks) {
    yield {
      database: request.database,
      credentials: request.credentials,
      type: request.type,
      precision: request.precision,
      points,
    };
  }
}
