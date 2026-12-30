from http import HTTPStatus
from typing import Any

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error_response import ErrorResponse
from ...models.import_security_mode import ImportSecurityMode
from ...models.security_document import SecurityDocument
from ...models.security_import_incomplete import SecurityImportIncomplete
from ...models.security_import_response import SecurityImportResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: SecurityDocument,
    mode: ImportSecurityMode,
    include_root: bool | Unset = UNSET,
    x_request_id: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_request_id, Unset):
        headers["X-Request-Id"] = x_request_id

    params: dict[str, Any] = {}

    json_mode = mode.value
    params["mode"] = json_mode

    params["includeRoot"] = include_root

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/api/v1/server/security/import",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ErrorResponse | SecurityImportIncomplete | SecurityImportResponse | None:
    if response.status_code == 200:
        response_200 = SecurityImportResponse.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = ErrorResponse.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = ErrorResponse.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = ErrorResponse.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = ErrorResponse.from_dict(response.json())

        return response_409

    if response.status_code == 412:
        response_412 = ErrorResponse.from_dict(response.json())

        return response_412

    if response.status_code == 500:
        response_500 = ErrorResponse.from_dict(response.json())

        return response_500

    if response.status_code == 503:
        response_503 = SecurityImportIncomplete.from_dict(response.json())

        return response_503

    if response.status_code == 504:
        response_504 = ErrorResponse.from_dict(response.json())

        return response_504

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[ErrorResponse | SecurityImportIncomplete | SecurityImportResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SecurityDocument,
    mode: ImportSecurityMode,
    include_root: bool | Unset = UNSET,
    x_request_id: str | Unset = UNSET,
) -> Response[ErrorResponse | SecurityImportIncomplete | SecurityImportResponse]:
    """Import users, groups and API tokens

     Installs a document the export returned (root only). The document is checked first: when it cannot
    be imported, the answer is a 400 that names every problem and nothing changes. root is never
    removed. The sessions of removed users, and of users whose password changed, are closed. On an HA
    cluster a follower checks the transport of the client connection, then forwards the request to the
    leader.

    Args:
        mode (ImportSecurityMode): Import mode
        include_root (bool | Unset):
        x_request_id (str | Unset):
        body (SecurityDocument): The users, groups and API tokens of a server, as the export
            returns them and the import takes them. It carries the password hashes: keep it like a
            password.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | SecurityImportIncomplete | SecurityImportResponse]
    """

    kwargs = _get_kwargs(
        body=body,
        mode=mode,
        include_root=include_root,
        x_request_id=x_request_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SecurityDocument,
    mode: ImportSecurityMode,
    include_root: bool | Unset = UNSET,
    x_request_id: str | Unset = UNSET,
) -> ErrorResponse | SecurityImportIncomplete | SecurityImportResponse | None:
    """Import users, groups and API tokens

     Installs a document the export returned (root only). The document is checked first: when it cannot
    be imported, the answer is a 400 that names every problem and nothing changes. root is never
    removed. The sessions of removed users, and of users whose password changed, are closed. On an HA
    cluster a follower checks the transport of the client connection, then forwards the request to the
    leader.

    Args:
        mode (ImportSecurityMode): Import mode
        include_root (bool | Unset):
        x_request_id (str | Unset):
        body (SecurityDocument): The users, groups and API tokens of a server, as the export
            returns them and the import takes them. It carries the password hashes: keep it like a
            password.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | SecurityImportIncomplete | SecurityImportResponse
    """

    return sync_detailed(
        client=client,
        body=body,
        mode=mode,
        include_root=include_root,
        x_request_id=x_request_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SecurityDocument,
    mode: ImportSecurityMode,
    include_root: bool | Unset = UNSET,
    x_request_id: str | Unset = UNSET,
) -> Response[ErrorResponse | SecurityImportIncomplete | SecurityImportResponse]:
    """Import users, groups and API tokens

     Installs a document the export returned (root only). The document is checked first: when it cannot
    be imported, the answer is a 400 that names every problem and nothing changes. root is never
    removed. The sessions of removed users, and of users whose password changed, are closed. On an HA
    cluster a follower checks the transport of the client connection, then forwards the request to the
    leader.

    Args:
        mode (ImportSecurityMode): Import mode
        include_root (bool | Unset):
        x_request_id (str | Unset):
        body (SecurityDocument): The users, groups and API tokens of a server, as the export
            returns them and the import takes them. It carries the password hashes: keep it like a
            password.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ErrorResponse | SecurityImportIncomplete | SecurityImportResponse]
    """

    kwargs = _get_kwargs(
        body=body,
        mode=mode,
        include_root=include_root,
        x_request_id=x_request_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SecurityDocument,
    mode: ImportSecurityMode,
    include_root: bool | Unset = UNSET,
    x_request_id: str | Unset = UNSET,
) -> ErrorResponse | SecurityImportIncomplete | SecurityImportResponse | None:
    """Import users, groups and API tokens

     Installs a document the export returned (root only). The document is checked first: when it cannot
    be imported, the answer is a 400 that names every problem and nothing changes. root is never
    removed. The sessions of removed users, and of users whose password changed, are closed. On an HA
    cluster a follower checks the transport of the client connection, then forwards the request to the
    leader.

    Args:
        mode (ImportSecurityMode): Import mode
        include_root (bool | Unset):
        x_request_id (str | Unset):
        body (SecurityDocument): The users, groups and API tokens of a server, as the export
            returns them and the import takes them. It carries the password hashes: keep it like a
            password.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ErrorResponse | SecurityImportIncomplete | SecurityImportResponse
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            mode=mode,
            include_root=include_root,
            x_request_id=x_request_id,
        )
    ).parsed
