from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.server_command_response import ServerCommandResponse
from ...types import Response


def _get_kwargs(
    database: str,
    archive: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/api/v1/server/backups/{database}/{archive}".format(
            database=quote(str(database), safe=""),
            archive=quote(str(archive), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | ServerCommandResponse | None:
    if response.status_code == 200:
        response_200 = ServerCommandResponse.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = ErrorResponse.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = ErrorResponse.from_dict(response.json())

        return response_404

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ErrorResponse | ServerCommandResponse]:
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
) -> Response[ErrorResponse | ServerCommandResponse]:
    """Delete a backup archive

     Root only. The node that is asked serves its own archives and never forwards the request to the
    leader: an archive is on the node that wrote it, which the answer of the 'trigger backup' command
    names in 'server'. The archive is addressed by the database name and the file name that 'trigger
    backup' and 'list backups' report. A name that is not a plain '.zip' file name, an archive that does
    not exist, and an archive that is a symbolic link are all answered 404 the same way.Removes the
    archive and its SHA-256 file. The archive decides the answer: if only the SHA-256 file cannot be
    removed, the answer is still 200 and the log of the server says so.

    Args:
        database (str):
        archive (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ServerCommandResponse]
    """

    kwargs = _get_kwargs(
        database=database,
        archive=archive,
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
) -> ErrorResponse | ServerCommandResponse | None:
    """Delete a backup archive

     Root only. The node that is asked serves its own archives and never forwards the request to the
    leader: an archive is on the node that wrote it, which the answer of the 'trigger backup' command
    names in 'server'. The archive is addressed by the database name and the file name that 'trigger
    backup' and 'list backups' report. A name that is not a plain '.zip' file name, an archive that does
    not exist, and an archive that is a symbolic link are all answered 404 the same way.Removes the
    archive and its SHA-256 file. The archive decides the answer: if only the SHA-256 file cannot be
    removed, the answer is still 200 and the log of the server says so.

    Args:
        database (str):
        archive (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ServerCommandResponse
    """

    return sync_detailed(
        database=database,
        archive=archive,
        client=client,
    ).parsed


async def asyncio_detailed(
    database: str,
    archive: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ErrorResponse | ServerCommandResponse]:
    """Delete a backup archive

     Root only. The node that is asked serves its own archives and never forwards the request to the
    leader: an archive is on the node that wrote it, which the answer of the 'trigger backup' command
    names in 'server'. The archive is addressed by the database name and the file name that 'trigger
    backup' and 'list backups' report. A name that is not a plain '.zip' file name, an archive that does
    not exist, and an archive that is a symbolic link are all answered 404 the same way.Removes the
    archive and its SHA-256 file. The archive decides the answer: if only the SHA-256 file cannot be
    removed, the answer is still 200 and the log of the server says so.

    Args:
        database (str):
        archive (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | ServerCommandResponse]
    """

    kwargs = _get_kwargs(
        database=database,
        archive=archive,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    database: str,
    archive: str,
    *,
    client: AuthenticatedClient | Client,
) -> ErrorResponse | ServerCommandResponse | None:
    """Delete a backup archive

     Root only. The node that is asked serves its own archives and never forwards the request to the
    leader: an archive is on the node that wrote it, which the answer of the 'trigger backup' command
    names in 'server'. The archive is addressed by the database name and the file name that 'trigger
    backup' and 'list backups' report. A name that is not a plain '.zip' file name, an archive that does
    not exist, and an archive that is a symbolic link are all answered 404 the same way.Removes the
    archive and its SHA-256 file. The archive decides the answer: if only the SHA-256 file cannot be
    removed, the answer is still 200 and the log of the server says so.

    Args:
        database (str):
        archive (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | ServerCommandResponse
    """

    return (
        await asyncio_detailed(
            database=database,
            archive=archive,
            client=client,
        )
    ).parsed
