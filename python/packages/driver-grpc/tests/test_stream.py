from __future__ import annotations

from collections.abc import AsyncIterator, Generator, Iterator
from typing import cast

import pytest
from arcadedb_driver_grpc import InsertStreamRequest, TimeSeriesWriteStreamRequest, create_client, messages

from .conftest import RecordingServicer


def test_flattens_batches_into_individual_records(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    target, servicer = fake_server
    servicer.stream_batches = [["#1:0", "#1:1"], ["#1:2"]]
    with create_client(target) as client:
        rids = [r.rid for r in client.stream_query(messages.StreamQueryRequest(database="db", query="SELECT 1"))]
    assert rids == ["#1:0", "#1:1", "#1:2"]


def test_an_empty_stream_yields_nothing_rather_than_raising(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    target, servicer = fake_server
    servicer.stream_batches = []
    with create_client(target) as client:
        assert list(client.stream_query(messages.StreamQueryRequest(database="db", query="SELECT 1"))) == []


def test_the_terminal_batch_facets_reach_on_facets(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    target, servicer = fake_server
    servicer.stream_batches = [["#1:0"]]
    servicer.stream_facets = messages.GrpcFacets(exact=True, patched=1)
    seen: list[messages.GrpcFacets] = []
    with create_client(target) as client:
        request = messages.StreamQueryRequest(database="db", query="SELECT FROM V FACETS tags TERMS")
        rids = [r.rid for r in client.stream_query(request, on_facets=seen.append)]
    assert rids == ["#1:0"]
    assert seen == [servicer.stream_facets]


def test_retrieval_mode_and_batch_size_pass_through_untouched(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    # The wrapper must pick NO defaults: CURSOR, MATERIALIZE_ALL and PAGED have
    # materially different memory and consistency behaviour that only the caller can judge.
    target, servicer = fake_server
    with create_client(target) as client:
        list(
            client.stream_query(
                messages.StreamQueryRequest(
                    database="db",
                    query="SELECT 1",
                    batch_size=7,
                    retrieval_mode=messages.StreamQueryRequest.RetrievalMode.PAGED,
                )
            )
        )
    sent = servicer.stream_query_requests[0]
    assert sent.batch_size == 7
    assert sent.retrieval_mode == messages.StreamQueryRequest.RetrievalMode.PAGED


def test_a_request_with_no_batch_size_sends_no_batch_size(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    target, servicer = fake_server
    with create_client(target) as client:
        list(client.stream_query(messages.StreamQueryRequest(database="db", query="SELECT 1")))
    assert servicer.stream_query_requests[0].batch_size == 0


def _records(*rids: str) -> list[messages.GrpcRecord]:
    return [messages.GrpcRecord(rid=rid) for rid in rids]


def test_envelope_bookkeeping_across_several_chunks(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    target, servicer = fake_server
    with create_client(target) as client:
        summary = client.insert_stream(
            InsertStreamRequest(database="db", chunks=[_records("a"), _records("b"), _records("c")])
        )

    chunks = servicer.insert_chunks
    assert len(chunks) == 3
    assert [c.chunk_seq for c in chunks] == [1, 2, 3]
    # One session id, stable for the whole stream, and non-empty.
    assert len({c.session_id for c in chunks}) == 1
    assert chunks[0].session_id != ""
    # `database` on the FIRST chunk only, per the .proto contract.
    assert chunks[0].database == "db"
    assert [c.database for c in chunks[1:]] == ["", ""]
    # `last` on the FINAL chunk only.
    assert [c.last for c in chunks] == [False, False, True]
    assert summary.received == 3


def test_the_client_does_not_set_options_database(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    # `database` travels on the first chunk only, as the .proto specifies, and nowhere else.
    # Clients up to 0.2.0 also mirrored it into `options.database`, a workaround for
    # ArcadeData/arcadedb#6597 (servers before 26.9.1 read the database only from
    # InsertOptions). Every supported server carries the fix, so the mirror was retired in
    # 0.3.0; this pins that it does not come back. Measured against real servers: a
    # chunk-only `database` inserts 2 of 2 rows on 26.9.1 and later, 0 of 2 on 26.8.1.
    target, servicer = fake_server
    with create_client(target) as client:
        client.insert_stream(InsertStreamRequest(database="db", chunks=[_records("a"), _records("b")]))
    sent = servicer.insert_chunks
    assert [c.database for c in sent] == ["db", ""]
    assert [c.options.database for c in sent] == ["", ""]


def test_the_callers_options_pass_through_unchanged_on_every_chunk(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    # `_build_chunk` copies the caller's options onto EVERY chunk, not just the first:
    # asserting only chunk 1 would pass for an implementation that dropped `options` after
    # it. The copy is exact - nothing added, nothing removed - and is made into the chunk's
    # own message, so the caller's InsertOptions is not mutated.
    target, servicer = fake_server
    options = messages.InsertOptions(target_class="Person", server_batch_size=32)
    with create_client(target) as client:
        client.insert_stream(InsertStreamRequest(database="db", chunks=[_records("a"), _records("b")], options=options))

    sent = servicer.insert_chunks
    assert len(sent) == 2
    assert [c.options for c in sent] == [options, options]
    assert options == messages.InsertOptions(target_class="Person", server_batch_size=32)


def test_a_database_the_caller_put_in_options_is_sent_as_given(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    # The wrapper neither sets nor clears `options.database`: a caller who fills it in
    # themselves gets exactly that value, on every chunk, even when it differs from
    # `request.database` - reconciling the two is the server's business, not this wrapper's.
    target, servicer = fake_server
    options = messages.InsertOptions(database="other")
    with create_client(target) as client:
        client.insert_stream(InsertStreamRequest(database="db", chunks=[_records("a"), _records("b")], options=options))

    sent = servicer.insert_chunks
    assert [c.database for c in sent] == ["db", ""]
    assert [c.options.database for c in sent] == ["other", "other"]
    assert options == messages.InsertOptions(database="other")


def test_an_empty_stream_sends_one_empty_final_chunk_rather_than_raising(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    # A filter that matched nothing is a legitimate outcome, not an error - the same
    # principle both READMEs argue for `truncated`. M1b verified against a real server
    # that such a chunk is accepted cleanly and answers an all-zero InsertSummary.
    target, servicer = fake_server
    with create_client(target) as client:
        summary = client.insert_stream(InsertStreamRequest(database="db", chunks=[]))

    assert len(servicer.insert_chunks) == 1
    only = servicer.insert_chunks[0]
    assert list(only.rows) == []
    assert only.last is True
    assert only.chunk_seq == 1
    assert only.database == "db"
    assert only.options.database == ""
    assert summary.received == 0


def test_a_none_row_batch_is_not_confused_with_end_of_stream(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    # `next(iterator, None)` would conflate a `None` row batch - easy to produce from a
    # `dict.get()` in a batching helper, and not statically ruled out for an untyped
    # caller - with genuine end-of-stream, silently dropping every chunk after it: the
    # server would report a smaller `received` and nothing would raise anywhere. The
    # private `_EndOfStream` sentinel closes that hole.
    target, servicer = fake_server
    with create_client(target) as client:
        client.insert_stream(
            InsertStreamRequest(
                database="db",
                chunks=[_records("a"), None, _records("c")],  # type: ignore[list-item]  # deliberately off-contract
            )
        )
    chunks = servicer.insert_chunks
    assert len(chunks) == 3
    assert [c.chunk_seq for c in chunks] == [1, 2, 3]
    assert [c.last for c in chunks] == [False, False, True]
    assert [list(c.rows) for c in chunks] == [[messages.GrpcRecord(rid="a")], [], [messages.GrpcRecord(rid="c")]]


def test_the_callers_iterator_is_finalised_when_the_stream_ends() -> None:
    # The chunk iterator is pulled MANUALLY, because knowing which chunk is last needs
    # one-element lookahead. Manual pulling means finalisation is not automatic, so the
    # caller's own `finally` - closing a file handle, a cursor - must still run.
    #
    # Kept as documentation of intent only: this exhaustion-only case cannot actually
    # fail. Draining a generator to `StopIteration` already runs its own `finally`
    # regardless of what the consumer does - see
    # `test_the_callers_iterator_is_finalised_when_the_stream_is_abandoned` below for the
    # case that genuinely exercises `_envelope_chunks_inner`'s `try/finally`.
    closed = False

    def chunks() -> Iterator[list[messages.GrpcRecord]]:
        nonlocal closed
        try:
            yield _records("a")
            yield _records("b")
        finally:
            closed = True

    from arcadedb_driver_grpc.stream import _envelope_chunks

    list(_envelope_chunks(InsertStreamRequest(database="db", chunks=chunks()), "session-1"))
    assert closed is True


def test_the_callers_iterator_is_finalised_when_the_stream_is_abandoned() -> None:
    # The discriminating case: the RPC (or the caller) stops consuming mid-stream while a
    # reference to the caller's iterator survives - which is the real situation, because
    # `InsertStreamRequest.chunks` holds that reference and defeats ordinary
    # refcount-triggered cleanup. Without `_envelope_chunks_inner`'s `try/finally`, `chunks()`
    # below would stay suspended forever, its own `finally` (closing a file handle, a
    # database cursor) never running.
    closed = False

    def chunks() -> Iterator[list[messages.GrpcRecord]]:
        nonlocal closed
        try:
            yield _records("a")
            yield _records("b")
            yield _records("c")
        finally:
            closed = True

    from arcadedb_driver_grpc.stream import _envelope_chunks

    request = InsertStreamRequest(database="db", chunks=chunks())  # keeps the generator alive
    # `_envelope_chunks`'s declared return type is the narrower `Iterator`, which has no
    # `.close()` - but it is always, in fact, a generator, and that is exactly the
    # abandonment behaviour this test exercises.
    envelope = cast(Generator[messages.InsertChunk, None, None], _envelope_chunks(request, "session-1"))
    next(envelope)
    envelope.close()
    assert closed is True


class _ChunksWithADataCloseAttribute:
    """An iterator carrying an unrelated `close` attribute that is plain data, not a method."""

    def __init__(self) -> None:
        self.close = "not a cleanup hook"
        self._rows = iter([_records("a"), _records("b")])

    def __iter__(self) -> Iterator[list[messages.GrpcRecord]]:
        return self

    def __next__(self) -> list[messages.GrpcRecord]:
        return next(self._rows)


def test_a_non_callable_close_attribute_does_not_raise_during_finalisation() -> None:
    # `getattr(iterator, "close", None)` alone is not enough: a caller's iterable can
    # legitimately carry an attribute named `close` that is plain data, unrelated to
    # generator cleanup - `callable(...)` is what tells the two apart. Before this fix,
    # `_envelope_chunks_inner`'s `if close is not None: close()` would try to CALL that
    # data value here and raise `TypeError: 'str' object is not callable`, instead of
    # leaving it alone.
    from arcadedb_driver_grpc.stream import _envelope_chunks

    request = InsertStreamRequest(database="db", chunks=_ChunksWithADataCloseAttribute())
    assert len(list(_envelope_chunks(request, "session-1"))) == 2


def test_an_async_iterable_is_rejected_before_grpc_ever_sees_it(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    # The isinstance guard used to live inside `_envelope_chunks`'s own generator body,
    # which does not run at all until the first `next()` pull - here, only once grpc
    # starts consuming the request iterator to open the RPC. That made the TypeError
    # below never reach the caller: grpc caught it inside its own request-consumption
    # loop and re-raised an opaque `_InactiveRpcError` instead. Driving this through
    # `client.insert_stream` (not the private `_envelope_chunks` directly) is what
    # actually exercises that failure mode - a test calling `_envelope_chunks` directly
    # would pass even with the guard back inside the generator, and hide the defect.
    class _AsyncChunks:
        async def __aiter__(self) -> AsyncIterator[list[messages.GrpcRecord]]:
            yield _records("a")

    target, servicer = fake_server
    with create_client(target) as client, pytest.raises(TypeError, match="async iterable"):
        client.insert_stream(InsertStreamRequest(database="db", chunks=_AsyncChunks()))
    # No RPC was ever opened: the guard fired before grpc saw a single chunk.
    assert servicer.insert_chunks == []


def _points(*types: str) -> list[messages.TimeSeriesPoint]:
    return [messages.TimeSeriesPoint(type=t, timestamp=1) for t in types]


def test_write_stream_returns_the_summary_whole(fake_server: tuple[str, RecordingServicer]) -> None:
    # A successful RPC can still drop points. Asserting only that it returned would pass
    # against a wrapper that discarded the reasons (D-M6-3).
    target, servicer = fake_server
    servicer.ts_summary = messages.TimeSeriesWriteSummary(
        received=5, written=3, dropped=2, unknown_types=["nosuchtype"], unavailable_types=["cold"]
    )
    with create_client(target) as client:
        summary = client.time_series_write_stream(
            TimeSeriesWriteStreamRequest(
                database="db", type="cpu", precision=messages.TS_PRECISION_SECONDS, chunks=iter([[]])
            )
        )

    assert summary.written == 3
    assert summary.dropped == 2
    assert list(summary.unknown_types) == ["nosuchtype"]
    assert list(summary.unavailable_types) == ["cold"]


def test_write_stream_sets_the_envelope_on_every_chunk(fake_server: tuple[str, RecordingServicer]) -> None:
    # Unlike `insert_stream`, which sends `database` on the first chunk only,
    # `TimeSeriesWriteChunk` declares no session/sequence/last fields at all - `database`,
    # `credentials`, `type` and `precision` are simply set on EVERY chunk, the
    # contract-faithful reading of the .proto.
    target, servicer = fake_server
    points = _points("cpu")
    credentials = messages.DatabaseCredentials(username="root", password="playwithdata")
    with create_client(target) as client:
        client.time_series_write_stream(
            TimeSeriesWriteStreamRequest(
                database="db",
                type="cpu",
                precision=messages.TS_PRECISION_SECONDS,
                chunks=iter([points, points]),
                credentials=credentials,
            )
        )

    assert len(servicer.ts_chunks) == 2
    for chunk in servicer.ts_chunks:
        assert chunk.database == "db"
        assert chunk.type == "cpu"
        assert chunk.precision == messages.TS_PRECISION_SECONDS
        assert chunk.credentials.username == "root"


def test_write_stream_sends_zero_chunks_for_an_empty_stream(fake_server: tuple[str, RecordingServicer]) -> None:
    # Mirrors Task 2's TypeScript twin: unlike `insert_stream`, which special-cases an
    # empty `chunks` into a single empty final chunk (there is a first-chunk-only
    # `database` field that would otherwise never be sent), `TimeSeriesWriteChunk` has no
    # such field to force that workaround, so an empty `chunks` here sends ZERO wire
    # chunks. The server accepts this cleanly: the call does not raise and returns an
    # all-zero `TimeSeriesWriteSummary` with all three type lists empty.
    target, servicer = fake_server
    with create_client(target) as client:
        client.time_series_write_stream(
            TimeSeriesWriteStreamRequest(database="db", type="cpu", precision=messages.TS_PRECISION_SECONDS, chunks=[])
        )
    assert servicer.ts_chunks == []


def test_write_stream_an_async_iterable_is_rejected_before_grpc_ever_sees_it(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    # Same eager-validation split as `insert_stream`'s: the TypeError has to raise
    # synchronously in the caller's own frame, before grpc opens the RPC and starts
    # consuming the request iterator - otherwise grpc swallows it and re-raises an opaque
    # `_InactiveRpcError` instead.
    class _AsyncChunks:
        async def __aiter__(self) -> AsyncIterator[list[messages.TimeSeriesPoint]]:
            yield _points("cpu")

    target, servicer = fake_server
    with create_client(target) as client, pytest.raises(TypeError, match="async iterable"):
        client.time_series_write_stream(
            TimeSeriesWriteStreamRequest(
                database="db", type="cpu", precision=messages.TS_PRECISION_SECONDS, chunks=_AsyncChunks()
            )
        )
    assert servicer.ts_chunks == []


def test_write_stream_the_callers_iterator_is_finalised_when_the_stream_is_abandoned() -> None:
    # The twin of `test_the_callers_iterator_is_finalised_when_the_stream_is_abandoned`: a
    # plain Python `for` loop never closes the iterable it consumes on early abandonment,
    # so this wrapper must forward the close explicitly, exactly like `insert_stream`'s
    # does - even though the TypeScript twin needs no equivalent, because a JS
    # `for await...of` loop DOES close its iterator on abrupt completion (IteratorClose).
    closed = False

    def chunks() -> Iterator[list[messages.TimeSeriesPoint]]:
        nonlocal closed
        try:
            yield _points("a")
            yield _points("b")
            yield _points("c")
        finally:
            closed = True

    from arcadedb_driver_grpc.stream import _envelope_time_series_chunks

    request = TimeSeriesWriteStreamRequest(
        database="db", type="cpu", precision=messages.TS_PRECISION_SECONDS, chunks=chunks()
    )
    envelope = cast(Generator[messages.TimeSeriesWriteChunk, None, None], _envelope_time_series_chunks(request))
    next(envelope)
    envelope.close()
    assert closed is True


def test_time_series_query_yields_each_result_message_unflattened(
    fake_server: tuple[str, RecordingServicer],
) -> None:
    # Deliberately thinner than `stream_query`: `TimeSeriesQueryResult` cannot be
    # flattened the way `QueryResult` batches are, because `truncated`/`last` are
    # per-message and a raw answer's `rows` differ in shape from an aggregated answer's
    # `buckets`.
    target, servicer = fake_server
    servicer.ts_query_results = [
        messages.TimeSeriesQueryResult(type="cpu", columns=["ts", "v"], last=False),
        messages.TimeSeriesQueryResult(type="cpu", columns=["ts", "v"], last=True, truncated=True),
    ]
    with create_client(target) as client:
        results = list(client.time_series_query(messages.TimeSeriesQueryRequest(database="db", type="cpu")))

    assert [r.last for r in results] == [False, True]
    assert results[1].truncated is True


def test_time_series_query_an_empty_stream_yields_nothing(fake_server: tuple[str, RecordingServicer]) -> None:
    target, servicer = fake_server
    servicer.ts_query_results = []
    with create_client(target) as client:
        assert list(client.time_series_query(messages.TimeSeriesQueryRequest(database="db", type="cpu"))) == []
