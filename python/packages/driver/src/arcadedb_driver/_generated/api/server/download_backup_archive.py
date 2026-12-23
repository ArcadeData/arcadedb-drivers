from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    database: str,
    archive: str,
    *,
    range_: str | Unset = UNSET,
    if_range: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(range_, Unset):
        headers["Range"] = range_

    if not isinstance(if_range, Unset):
        headers["If-Range"] = if_range

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/api/v1/server/backups/{database}/{archive}".format(
            database=quote(str(database), safe=""),
            archive=quote(str(archive), safe=""),
        ),
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> ErrorResponse | None:
    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = ErrorResponse.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = ErrorResponse.from_dict(response.json())

        return response_404

    if response.status_code == 416:
        response_416 = ErrorResponse.from_dict(response.json())

        return response_416

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx2.Response) -> Response[ErrorResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    database: str,
    archive: str,
    *,
    client: AuthenticatedClient | Client,
    range_: str | Unset = UNSET,
    if_range: str | Unset = UNSET,
) -> Response[ErrorResponse]:
    """Download a backup archive

     Root only. The node that is asked serves its own archives and never forwards the request to the
    leader: an archive is on the node that wrote it, which the answer of the 'trigger backup' command
    names in 'server'. The archive is addressed by the database name and the file name that 'trigger
    backup' and 'list backups' report. A name that is not a plain '.zip' file name, an archive that does
    not exist, and an archive that is a symbolic link are all answered 404 the same way.The body is the
    zip file, streamed without being held in memory. Its length is announced before the first byte, so a
    transfer that stops early is a broken connection, never a short answer that looks complete. One byte
    range is supported for a client that resumes a download ('Range', optionally with 'If-Range');
    several ranges, a malformed 'Range' and an 'If-Range' that is not the 'ETag' of this archive answer
    200 with the whole archive. A range that selects no byte of the archive answers 416. 'ETag' is the
    SHA-256 of the archive in double quotes, present only when the backup recorded one (an archive
    written by an older server has none). Clients should verify the SHA-256 of what they downloaded
    against it.

    Args:
        database (str):
        archive (str):
        range_ (str | Unset):
        if_range (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse]
    """

    kwargs = _get_kwargs(
        database=database,
        archive=archive,
        range_=range_,
        if_range=if_range,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    database: str,
    archive: str,
    *,
    client: AuthenticatedClient | Client,
    range_: str | Unset = UNSET,
    if_range: str | Unset = UNSET,
) -> ErrorResponse | None:
    """Download a backup archive

     Root only. The node that is asked serves its own archives and never forwards the request to the
    leader: an archive is on the node that wrote it, which the answer of the 'trigger backup' command
    names in 'server'. The archive is addressed by the database name and the file name that 'trigger
    backup' and 'list backups' report. A name that is not a plain '.zip' file name, an archive that does
    not exist, and an archive that is a symbolic link are all answered 404 the same way.The body is the
    zip file, streamed without being held in memory. Its length is announced before the first byte, so a
    transfer that stops early is a broken connection, never a short answer that looks complete. One byte
    range is supported for a client that resumes a download ('Range', optionally with 'If-Range');
    several ranges, a malformed 'Range' and an 'If-Range' that is not the 'ETag' of this archive answer
    200 with the whole archive. A range that selects no byte of the archive answers 416. 'ETag' is the
    SHA-256 of the archive in double quotes, present only when the backup recorded one (an archive
    written by an older server has none). Clients should verify the SHA-256 of what they downloaded
    against it.

    Args:
        database (str):
        archive (str):
        range_ (str | Unset):
        if_range (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse
    """

    return sync_detailed(
        database=database,
        archive=archive,
        client=client,
        range_=range_,
        if_range=if_range,
    ).parsed


async def asyncio_detailed(
    database: str,
    archive: str,
    *,
    client: AuthenticatedClient | Client,
    range_: str | Unset = UNSET,
    if_range: str | Unset = UNSET,
) -> Response[ErrorResponse]:
    """Download a backup archive

     Root only. The node that is asked serves its own archives and never forwards the request to the
    leader: an archive is on the node that wrote it, which the answer of the 'trigger backup' command
    names in 'server'. The archive is addressed by the database name and the file name that 'trigger
    backup' and 'list backups' report. A name that is not a plain '.zip' file name, an archive that does
    not exist, and an archive that is a symbolic link are all answered 404 the same way.The body is the
    zip file, streamed without being held in memory. Its length is announced before the first byte, so a
    transfer that stops early is a broken connection, never a short answer that looks complete. One byte
    range is supported for a client that resumes a download ('Range', optionally with 'If-Range');
    several ranges, a malformed 'Range' and an 'If-Range' that is not the 'ETag' of this archive answer
    200 with the whole archive. A range that selects no byte of the archive answers 416. 'ETag' is the
    SHA-256 of the archive in double quotes, present only when the backup recorded one (an archive
    written by an older server has none). Clients should verify the SHA-256 of what they downloaded
    against it.

    Args:
        database (str):
        archive (str):
        range_ (str | Unset):
        if_range (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse]
    """

    kwargs = _get_kwargs(
        database=database,
        archive=archive,
        range_=range_,
        if_range=if_range,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    database: str,
    archive: str,
    *,
    client: AuthenticatedClient | Client,
    range_: str | Unset = UNSET,
    if_range: str | Unset = UNSET,
) -> ErrorResponse | None:
    """Download a backup archive

     Root only. The node that is asked serves its own archives and never forwards the request to the
    leader: an archive is on the node that wrote it, which the answer of the 'trigger backup' command
    names in 'server'. The archive is addressed by the database name and the file name that 'trigger
    backup' and 'list backups' report. A name that is not a plain '.zip' file name, an archive that does
    not exist, and an archive that is a symbolic link are all answered 404 the same way.The body is the
    zip file, streamed without being held in memory. Its length is announced before the first byte, so a
    transfer that stops early is a broken connection, never a short answer that looks complete. One byte
    range is supported for a client that resumes a download ('Range', optionally with 'If-Range');
    several ranges, a malformed 'Range' and an 'If-Range' that is not the 'ETag' of this archive answer
    200 with the whole archive. A range that selects no byte of the archive answers 416. 'ETag' is the
    SHA-256 of the archive in double quotes, present only when the backup recorded one (an archive
    written by an older server has none). Clients should verify the SHA-256 of what they downloaded
    against it.

    Args:
        database (str):
        archive (str):
        range_ (str | Unset):
        if_range (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse
    """

    return (
        await asyncio_detailed(
            database=database,
            archive=archive,
            client=client,
            range_=range_,
            if_range=if_range,
        )
    ).parsed
