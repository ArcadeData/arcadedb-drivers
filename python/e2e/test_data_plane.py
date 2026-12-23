"""End-to-end tests against a real ArcadeDB server. Requires Docker."""

from __future__ import annotations

from typing import Any

import pytest
from arcadedb_driver import (
    ArcadeDBDatabase,
    ArcadeDBError,
    ArcadeDBServer,
    AsyncArcadeDBServer,
    IsolationLevel,
    TimeSeriesWriteError,
    basic_auth,
)
from arcadedb_driver._generated.models.full_text_search_response_similarity import (
    FullTextSearchResponseSimilarity,
)
from arcadedb_driver._generated.models.nd_json_query_event import NdJsonQueryEvent
from arcadedb_driver._generated.models.nd_json_query_event_stats import NdJsonQueryEventStats
from arcadedb_driver._generated.types import Unset

from .conftest import ROOT_PASSWORD


def test_sync_round_trip(base_url: str, database: str) -> None:
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        assert srv.ready() is True
        assert database in srv.list_databases()
        assert srv.exists(database) is True

        db = srv.db(database)
        db.command(language="sql", command="CREATE VERTEX TYPE PersonSync IF NOT EXISTS")
        db.command(language="sql", command="INSERT INTO PersonSync SET name = 'Ada', age = 36")

        env = db.query(
            language="sql",
            command="SELECT FROM PersonSync WHERE age > :min",
            params={"min": 18},
        )
        assert [row["name"] for row in env.result] == ["Ada"]
        assert env.truncated is False


def test_command_honours_limit(base_url: str, database: str) -> None:
    # Issue #151: `command` used to send no limit, so a result past the server default came
    # back truncated with no way to lift it.
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        db.command(language="sql", command="CREATE DOCUMENT TYPE CmdLimit IF NOT EXISTS")
        db.command(language="sql", command="INSERT INTO CmdLimit (n) VALUES (1),(2),(3)")

        capped = db.command(language="sql", command="SELECT FROM CmdLimit", limit=1)
        assert (len(capped.result), capped.returned, capped.truncated) == (1, 1, True)

        everything = db.command(language="sql", command="SELECT FROM CmdLimit", limit=-1)
        assert (len(everything.result), everything.truncated) == (3, False)


def test_explain_returns_the_plan_in_the_envelope(base_url: str, database: str) -> None:
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        db.command(language="sql", command="CREATE VERTEX TYPE ExplainSync IF NOT EXISTS")

        env = db.query(language="sql", command="SELECT FROM ExplainSync")
        assert env.explain is None
        assert env.explain_plan is None

        env = db.query(language="sql", command="EXPLAIN SELECT FROM ExplainSync")
        assert isinstance(env.explain, str)
        assert env.explain != ""
        assert isinstance(env.explain_plan, dict)
        assert env.explain_plan
        assert env.result == []
        assert env.returned == 0


@pytest.mark.asyncio
async def test_explain_returns_the_plan_in_the_envelope_async(base_url: str, database: str) -> None:
    async with AsyncArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        await db.command(language="sql", command="CREATE VERTEX TYPE ExplainAsync IF NOT EXISTS")

        env = await db.query(language="sql", command="EXPLAIN SELECT FROM ExplainAsync")
        assert isinstance(env.explain, str)
        assert env.explain != ""
        assert isinstance(env.explain_plan, dict)
        assert env.explain_plan
        assert env.result == []
        assert env.returned == 0


def test_a_transaction_commits(base_url: str, database: str) -> None:
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        db.command(language="sql", command="CREATE VERTEX TYPE TxCommit IF NOT EXISTS")

        with db.transaction() as tx:
            tx.command(language="sql", command="INSERT INTO TxCommit SET n = 1")

        env = db.query(language="sql", command="SELECT count(*) AS c FROM TxCommit")
        assert env.result[0]["c"] == 1


def test_a_transaction_rolls_back_on_an_exception(base_url: str, database: str) -> None:
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        db.command(language="sql", command="CREATE VERTEX TYPE TxRollback IF NOT EXISTS")

        with pytest.raises(RuntimeError), db.transaction() as tx:
            tx.command(language="sql", command="INSERT INTO TxRollback SET n = 1")
            raise RuntimeError("abort")

        env = db.query(language="sql", command="SELECT count(*) AS c FROM TxRollback")
        assert env.result[0]["c"] == 0


def test_a_bad_query_raises_arcadedb_error_with_a_request_id(base_url: str, database: str) -> None:
    with (
        ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv,
        pytest.raises(ArcadeDBError) as caught,
    ):
        srv.db(database).query(language="sql", command="SELCT nonsense")

    assert caught.value.status >= 400
    assert caught.value.request_id is not None


def test_a_query_tag_is_accepted_by_a_real_server(base_url: str, database: str) -> None:
    # Proves only that the server accepts the X-ArcadeDB-Query-Tag header on each call that sends
    # it; seeing the label in `list queries` would need a statement still running when it is read.
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        assert db.query(language="sql", command="SELECT 1 AS one", query_tag="e2e-query").result == [{"one": 1}]
        db.command(language="sql", command="SELECT 1", query_tag="e2e-command")
        records = list(db.query_stream(language="sql", command="SELECT 1 AS one", query_tag="e2e-stream"))
        assert records
        with db.transaction(query_tag="e2e-tx") as tx:
            tx.query(language="sql", command="SELECT 1")


def test_ts_write_naming_a_nonexistent_type_raises_time_series_write_error(base_url: str, database: str) -> None:
    with (
        ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv,
        pytest.raises(TimeSeriesWriteError) as caught,
    ):
        srv.db(database).ts.write(line_protocol="NoSuchTsType,host=a value=1 1700000000000000000")

    assert caught.value.status == 400
    assert "NoSuchTsType" in caught.value.unknown_types
    assert caught.value.dropped is not None and caught.value.dropped > 0
    assert caught.value.written == 0


@pytest.mark.asyncio
async def test_async_round_trip(base_url: str, database: str) -> None:
    async with AsyncArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        assert await srv.ready() is True

        db = srv.db(database)
        await db.command(language="sql", command="CREATE VERTEX TYPE PersonAsync IF NOT EXISTS")

        async with db.transaction() as tx:
            await tx.command(language="sql", command="INSERT INTO PersonAsync SET name = 'Grace'")

        env = await db.query(language="sql", command="SELECT FROM PersonAsync")
        assert [row["name"] for row in env.result] == ["Grace"]


def test_vector_search_returns_a_non_empty_nearest_first_result(
    base_url: str, database: str, vector_index: tuple[str, str]
) -> None:
    vector_index_name, _ = vector_index
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        result = srv.db(database).vector.search(index_name=vector_index_name, query_vector=[1, 0, 0, 0], k=10)

    results = result.results
    assert isinstance(results, list)  # narrows past `list[...] | Unset` for mypy and for `len()`
    assert len(results) > 0
    assert result.count == 3
    # k (10) exceeds the row count (3): the candidate window was never filled, so this is a
    # complete answer, not a partial one that happens to look complete.
    assert result.truncated is False
    # Nearest first: the query vector IS `red-apple`'s embedding, so its distance is exactly 0
    # and no later hit's distance is smaller.
    assert results[0].distance == 0
    distances = [d for r in results if isinstance(d := r.distance, float)]
    assert len(distances) == len(results)
    assert distances == sorted(distances)


def test_vector_search_with_a_smaller_k_fills_the_window_and_truncated_says_so(
    base_url: str, database: str, vector_index: tuple[str, str]
) -> None:
    # D-M5-2: truncated means the window was filled and more matches may exist. A caller
    # reading only `results` and ignoring this field would work off a partial answer silently.
    vector_index_name, _ = vector_index
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        result = srv.db(database).vector.search(index_name=vector_index_name, query_vector=[1, 0, 0, 0], k=2)

    assert result.count == 2
    assert result.truncated is True


def test_hybrid_search_fuses_both_legs_into_a_non_empty_result(
    base_url: str, database: str, vector_index: tuple[str, str]
) -> None:
    vector_index_name, fulltext_index_name = vector_index
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        result = srv.db(database).vector.hybrid(
            vector_index_name=vector_index_name,
            query_vector=[1, 0, 0, 0],
            fulltext_index_name=fulltext_index_name,
            fulltext_query="apple",
            k=10,
        )

    results = result.results
    assert isinstance(results, list)
    assert len(results) > 0
    assert result.count == 3
    assert result.truncated is False
    assert result.fused is True


def test_fulltext_search_matches_a_known_term_and_carries_no_truncated_field(
    base_url: str, database: str, vector_index: tuple[str, str]
) -> None:
    _, fulltext_index_name = vector_index
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        result = srv.db(database).vector.fulltext(query_text="apple", index_name=fulltext_index_name)

    results = result.results
    assert isinstance(results, list)
    assert len(results) > 0
    assert result.count == 2
    # Not False - ABSENT. FullTextSearchResponse carries no `truncated` field in the contract
    # at all, unlike VectorSearchResponse and HybridSearchResponse above (D-M5-2).
    assert not hasattr(result, "truncated")
    # 26.10.1 turned `similarity` from a free string into an enum, which makes the
    # exact casing the server sends load-bearing: a mismatch is a ValueError out of
    # `from_dict`, not a surprising string. Asserted here, against a real server, because
    # the unit fixture that claimed "bm25" was wrong for as long as it existed and only a
    # real response can settle it.
    assert result.similarity is FullTextSearchResponseSimilarity.BM25


@pytest.mark.asyncio
async def test_async_vector_hybrid_and_fulltext_search_all_return_non_empty_results(
    base_url: str, database: str, vector_index: tuple[str, str]
) -> None:
    vector_index_name, fulltext_index_name = vector_index
    async with AsyncArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        search = await db.vector.search(index_name=vector_index_name, query_vector=[1, 0, 0, 0], k=10)
        hybrid = await db.vector.hybrid(
            vector_index_name=vector_index_name,
            query_vector=[1, 0, 0, 0],
            fulltext_index_name=fulltext_index_name,
            fulltext_query="apple",
            k=10,
        )
        fulltext = await db.vector.fulltext(query_text="apple", index_name=fulltext_index_name)

    search_results = search.results
    hybrid_results = hybrid.results
    fulltext_results = fulltext.results
    assert isinstance(search_results, list) and len(search_results) > 0
    assert search.truncated is False
    assert isinstance(hybrid_results, list) and len(hybrid_results) > 0
    assert hybrid.fused is True
    assert isinstance(fulltext_results, list) and len(fulltext_results) > 0
    assert not hasattr(fulltext, "truncated")


# STREAM_ROW_COUNT and STREAM_PAYLOAD were worked out empirically against a live container before
# this fixture was written, not guessed - see task-4-report.md for the transcript of chunk counts
# measured at increasing row counts. A handful of rows arrives from a real server in a single
# ndjson chunk (one read of the decoder), which would let a decoder with no
# cross-chunk buffering at all pass this suite for the wrong reason - the exact defect
# `test_stream.py`'s fabricated-boundary cases target. 2000 rows of ~150 bytes each reliably
# splits the response across dozens of real reads.
STREAM_TYPE = "StreamRow"
STREAM_ROW_COUNT = 2000
STREAM_PAYLOAD = "x" * 100


@pytest.fixture(scope="module")
def stream_rows(base_url: str, database: str) -> int:
    """Creates `StreamRow` and inserts `STREAM_ROW_COUNT` rows once for the streaming tests below.

    Module-scoped, like `test_data_plane.py`'s own `vector_index` fixture in `conftest.py`: the
    DDL and the bulk insert run once no matter how many tests in this module use them. Returns the
    row count so a test that wants it does not need to repeat the module constant.
    """
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        db.command(language="sql", command=f"CREATE DOCUMENT TYPE {STREAM_TYPE} IF NOT EXISTS")
        db.command(language="sql", command=f"CREATE PROPERTY {STREAM_TYPE}.n INTEGER")
        db.command(language="sql", command=f"CREATE PROPERTY {STREAM_TYPE}.payload STRING")
        values = ",".join(f"({i},'{STREAM_PAYLOAD}')" for i in range(STREAM_ROW_COUNT))
        db.command(language="sql", command=f"INSERT INTO {STREAM_TYPE} (n, payload) VALUES {values}")
    return STREAM_ROW_COUNT


# BIG_PAYLOAD_SIZE is a second, different way to force a genuinely multi-chunk response: not many
# ordinarily-sized rows, but ONE record whose own ndjson line is large enough that a single write
# of it cannot be delivered to the client in one read. This matters because a large text field or
# a base64 blob big enough to land here is an ordinary shape, not an exotic one - a caller could
# plausibly store either - even though most rows are nowhere near this size and never take this
# path. The point of this test is not that the split is common; it is that the decoder must still
# reassemble it correctly on the rows where it does happen, which is the case where cross-chunk
# buffering is load-bearing against a real server rather than only against the fabricated
# boundaries in test_stream.py.
#
# The size was swept empirically against a live container (see task-4-report.md for the full
# table), not guessed. Payload sizes from 1,000 through 32,000 bytes never split across a real
# read, not once in repeated probing: ArcadeDB's response writer appears to issue one write() per
# output line, and TCP delivers a write that size as one segment on loopback as long as it stays
# under the client's own socket read buffer, so the record's line and the stats trailer always
# arrived as two whole chunks. Splitting starts to appear at 40,000 bytes, but unreliably - 2 of 5
# repeated runs split there against this client's transport (`httpx2`), 3 of 5 against the
# TypeScript client's (Node's `fetch`) - and the whole 40,000-65,000-byte band is non-deterministic
# run to run, consistent with the boundary being the client's own socket read-buffer size (chunk
# sizes cluster at 65536 bytes once a field is large enough to force several full buffers, matching
# what the 500,000-byte field used to first confirm the mechanism showed). Past that band,
# splitting becomes reliable: 70,000 and 80,000 bytes split on every one of 6 repeated runs against
# both this client's transport and the TypeScript client's; 90,000 and 95,000 bytes were
# additionally confirmed 6-for-6 against the TypeScript client's transport alone. 80,000 bytes sits
# in the middle of that reliable range: comfortably clear of the non-deterministic band with margin
# for a CI runner whose buffering differs slightly from this machine's, and nowhere near the
# 500,000 bytes it took to first confirm the mechanism existed.
BIG_FIELD_TYPE = "BigFieldRow"
BIG_PAYLOAD_SIZE = 80_000
# A cycling digit pattern, not a repeated single character: a decoder that drops, duplicates, or
# reorders a byte at the chunk boundary changes this string's content, not just its length, so
# comparing the reassembled value against this exact string catches corruption a length-only or
# all-the-same-character check would miss.
BIG_PAYLOAD = "".join(str(i % 10) for i in range(BIG_PAYLOAD_SIZE))


@pytest.fixture(scope="module")
def big_field_row(base_url: str, database: str) -> str:
    """Creates `BigFieldRow` and inserts one row carrying `BIG_PAYLOAD`, once.

    A separate type from `StreamRow`, not one more row added to it: mixing this row into
    `StreamRow` would change the row count `stream_rows`'s own tests assert on.
    """
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        db.command(language="sql", command=f"CREATE DOCUMENT TYPE {BIG_FIELD_TYPE} IF NOT EXISTS")
        db.command(language="sql", command=f"CREATE PROPERTY {BIG_FIELD_TYPE}.payload STRING")
        db.command(language="sql", command=f"INSERT INTO {BIG_FIELD_TYPE} SET payload = '{BIG_PAYLOAD}'")
    return BIG_FIELD_TYPE


def _stats(event: NdJsonQueryEvent) -> NdJsonQueryEventStats:
    assert not isinstance(event.stats, Unset)
    return event.stats


def _record(event: NdJsonQueryEvent) -> dict[str, Any]:
    assert not isinstance(event.record, Unset)
    return event.record.to_dict()


def test_stream_query_yields_records_and_a_stats_trailer_matching_what_arrived(
    base_url: str, database: str, stream_rows: int
) -> None:
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        events = list(db.query_stream(language="sql", command=f"SELECT FROM {STREAM_TYPE}", limit=-1))

    records = [e for e in events if not isinstance(e.record, Unset)]
    trailer = events[-1]  # the stats trailer is always the LAST event of a complete stream

    assert len(records) == stream_rows
    stats = _stats(trailer)
    assert stats.returned == len(records)
    assert stats.truncated is False


def test_stream_query_with_a_low_limit_reports_truncated_in_the_trailer(
    base_url: str, database: str, stream_rows: int
) -> None:
    cap = 500
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        events = list(db.query_stream(language="sql", command=f"SELECT FROM {STREAM_TYPE}", limit=cap))

    records = [e for e in events if not isinstance(e.record, Unset)]
    stats = _stats(events[-1])

    assert len(records) == cap
    assert stats.returned == cap
    assert stats.truncated is True


def test_buffered_query_returns_the_same_rows_streaming_did(base_url: str, database: str, stream_rows: int) -> None:
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        buffered = db.query(language="sql", command=f"SELECT FROM {STREAM_TYPE}", limit=-1)
        events = list(db.query_stream(language="sql", command=f"SELECT FROM {STREAM_TYPE}", limit=-1))

    # Compare the FULL row shape (both "n" and "payload"), not just "n" - StreamRow carries both
    # fields, and the property under test is that streaming did not change what the buffered path
    # returns, not merely that the two sides agree on one column.
    streamed_rows = sorted((_record(e) for e in events if not isinstance(e.record, Unset)), key=lambda r: r["n"])
    buffered_rows = sorted(buffered.result, key=lambda r: r["n"])

    assert buffered.truncated is False
    assert streamed_rows == buffered_rows
    assert len(buffered_rows) == stream_rows


def test_command_stream_also_streams_ndjson_from_a_real_server_for_a_read_only_command(
    base_url: str, database: str, stream_rows: int
) -> None:
    # The property under test is server-side, not client-side: `test_stream.py` already proves this
    # client sends the right Accept header and parses whatever it is handed, against a MOCKED
    # response - it cannot prove ArcadeDB actually honors that header on `/command` rather than
    # silently answering with a buffered `QueryResponse` regardless. If the server did that,
    # nothing else in this repository would catch it, since the unit tests never talk to a real
    # server. Asserting a `record` + `stats` shape here - not just "a list came back" - is what
    # rules that failure mode out: a buffered JSON body would not decode into these events at all.
    #
    # This does NOT use a mutating statement, unlike the read-only-vs-write asymmetry one might
    # expect a "command" test to cover. Verified empirically against a live container (see
    # task-4-report.md): ArcadeDB rejects `Accept: application/x-ndjson` on `/command` for any
    # non-read-only statement with 400 "The streaming encoding is available only for a read-only
    # statement, because its rows reach the client before the transaction commits: run this one
    # with 'Accept: application/json'" - a deliberate server-side rule (rows cannot stream to the
    # client ahead of a commit that might still roll back), not a gap in this client. A read-only
    # SELECT run through /command is the only statement shape /command can stream at all.
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        events = list(db.command_stream(language="sql", command=f"SELECT FROM {STREAM_TYPE} WHERE n < 5"))

    records = [e for e in events if not isinstance(e.record, Unset)]
    stats = _stats(events[-1])

    assert len(records) == 5
    assert stats.returned == 5


@pytest.mark.asyncio
async def test_async_command_stream_also_streams_ndjson_from_a_real_server_for_a_read_only_command(
    base_url: str, database: str, stream_rows: int
) -> None:
    # The async twin of the sync test above - nearly free given `stream_rows` already does its
    # setup once and is reusable by both sync and async tests, and worth having since Task 3 shipped
    # a real async transport (`httpx2.AsyncClient.stream()`), not just a sync one, for exactly this
    # endpoint.
    async with AsyncArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        events = [
            event async for event in db.command_stream(language="sql", command=f"SELECT FROM {STREAM_TYPE} WHERE n < 5")
        ]

    records = [e for e in events if not isinstance(e.record, Unset)]
    stats = _stats(events[-1])

    assert len(records) == 5
    assert stats.returned == 5


@pytest.mark.asyncio
async def test_async_stream_query_yields_records_and_a_stats_trailer(
    base_url: str, database: str, stream_rows: int
) -> None:
    async with AsyncArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        events = [
            event async for event in db.query_stream(language="sql", command=f"SELECT FROM {STREAM_TYPE}", limit=-1)
        ]

    records = [e for e in events if not isinstance(e.record, Unset)]
    stats = _stats(events[-1])

    assert len(records) == stream_rows
    assert stats.returned == len(records)
    assert stats.truncated is False


def test_stream_query_reassembles_a_single_record_whose_line_spans_multiple_real_reads(
    base_url: str, database: str, big_field_row: str
) -> None:
    # This is a DIFFERENT property from `stream_rows`'s tests above: those prove the response
    # arrives across many real reads; this one proves a single ndjson LINE really spans two of
    # them and still comes back whole. A test that only counted events here would pass against a
    # decoder that silently truncated `payload` at the chunk boundary - the value itself has to be
    # compared.
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        events = list(db.query_stream(language="sql", command=f"SELECT FROM {big_field_row}"))

    records = [e for e in events if not isinstance(e.record, Unset)]
    assert len(records) == 1
    payload = _record(records[0])["payload"]
    assert len(payload) == BIG_PAYLOAD_SIZE
    assert payload == BIG_PAYLOAD

    stats = _stats(events[-1])
    assert stats.returned == 1
    assert stats.truncated is False


def _seed_label_values(db: ArcadeDBDatabase, ts_type: str) -> None:
    # sensor=a at 1s and 2s, sensor=b at 9s.
    db.command(
        language="sql",
        command=f"CREATE TIMESERIES TYPE {ts_type} TIMESTAMP ts TAGS (sensor STRING) FIELDS (value DOUBLE)",
    )
    db.ts.write(
        line_protocol="".join(
            f"{ts_type},sensor={sensor} value=1 {ms}\n" for sensor, ms in [("a", 1000), ("a", 2000), ("b", 9000)]
        ),
        precision="ms",
    )


def test_promql_label_values_against_a_real_server(base_url: str, database: str) -> None:
    # The database is shared across the session, so `sensor` may carry other tests' values too
    # (none today) and `__name__` lists every time-series type: assert inclusion, not equality.
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        _seed_label_values(db, "PyLabelValues")

        assert {"a", "b"} <= set(db.promql.label_values("sensor").data)
        assert db.promql.label_values("sensor", start="0", end="4").data == ["a"]
        assert db.promql.label_values("sensor", start="8", end="10").data == ["b"]
        assert "PyLabelValues" in db.promql.label_values("__name__").data
        # A name that needs escaping still reaches the route (a mis-escaped one would 404).
        assert db.promql.label_values("no/such label").data == []


@pytest.mark.asyncio
async def test_async_promql_label_values_against_a_real_server(base_url: str, database: str) -> None:
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        _seed_label_values(srv.db(database), "PyLabelValuesAsync")

    async with AsyncArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        assert "PyLabelValuesAsync" in (await db.promql.label_values("__name__")).data
        assert (await db.promql.label_values("sensor", start="8", end="10")).data == ["b"]


@pytest.mark.parametrize(
    ("isolation_level", "second_read"),
    [("REPEATABLE_READ", "one"), ("READ_COMMITTED", "two"), (None, "two")],
)
def test_transaction_isolation_level(
    base_url: str, database: str, isolation_level: IsolationLevel | None, second_read: str
) -> None:
    # Issue #152: read one record twice inside the transaction while another session changes it
    # in between. REPEATABLE_READ keeps the first value; READ_COMMITTED, and the database's
    # default with no level, shows the committed change.
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        db.command(language="sql", command="CREATE DOCUMENT TYPE IsoDoc IF NOT EXISTS")
        rid = db.command(language="sql", command="INSERT INTO IsoDoc SET v = 'one'").result[0]["@rid"]
        with db.transaction(isolation_level=isolation_level) as tx:
            first = tx.query(language="sql", command=f"SELECT v FROM {rid}").result[0]["v"]
            db.command(language="sql", command=f"UPDATE {rid} SET v = 'two'")  # outside the transaction
            second = tx.query(language="sql", command=f"SELECT v FROM {rid}").result[0]["v"]
        assert (first, second) == ("one", second_read)


def test_command_returns_the_facets_of_a_facets_query(base_url: str, database: str) -> None:
    with ArcadeDBServer(base_url=base_url, auth=basic_auth("root", ROOT_PASSWORD)) as srv:
        db = srv.db(database)
        db.command(language="sql", command="CREATE DOCUMENT TYPE Faceted")
        db.command(language="sql", command="INSERT INTO Faceted SET tag = 'a'")

        env = db.command(language="sql", command="SELECT FROM Faceted FACETS tag TERMS")

    assert env.facets is not None
    assert env.facets["tag"]["buckets"] == [{"value": "a", "count": 1}]
