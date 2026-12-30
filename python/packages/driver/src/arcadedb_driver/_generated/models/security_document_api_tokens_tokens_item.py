from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.security_document_api_tokens_tokens_item_permissions import (
        SecurityDocumentApiTokensTokensItemPermissions,
    )


T = TypeVar("T", bound="SecurityDocumentApiTokensTokensItem")


@_attrs_define
class SecurityDocumentApiTokensTokensItem:
    """One issued API token, as metadata only

    Attributes:
        database (str): Database the token is scoped to. '*' means every database
        name (str): Token name, unique among issued tokens
        permissions (SecurityDocumentApiTokensTokensItemPermissions): Permissions the token carries, in the same shape a
            group's 'types' map takes
        token_hash (str): SHA-256 hex of the token. The handle DELETE names; the only one the server keeps
        created_at (int | Unset): Issue time as epoch milliseconds
        expired (bool | Unset): Whether this token's expiry has passed. Carried by the listing only. An expired token
            authenticates nobody, but it stays listed until the next token change retires it
        expires_at (int | Unset): Expiry as epoch milliseconds. 0 means the token does not expire
        token_suffix (str | Unset): Last characters of the plaintext token, so an operator can tell two entries apart
    """

    database: str
    name: str
    permissions: SecurityDocumentApiTokensTokensItemPermissions
    token_hash: str
    created_at: int | Unset = UNSET
    expired: bool | Unset = UNSET
    expires_at: int | Unset = UNSET
    token_suffix: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        database = self.database

        name = self.name

        permissions = self.permissions.to_dict()

        token_hash = self.token_hash

        created_at = self.created_at

        expired = self.expired

        expires_at = self.expires_at

        token_suffix = self.token_suffix

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "database": database,
                "name": name,
                "permissions": permissions,
                "tokenHash": token_hash,
            }
        )
        if created_at is not UNSET:
            field_dict["createdAt"] = created_at
        if expired is not UNSET:
            field_dict["expired"] = expired
        if expires_at is not UNSET:
            field_dict["expiresAt"] = expires_at
        if token_suffix is not UNSET:
            field_dict["tokenSuffix"] = token_suffix

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.security_document_api_tokens_tokens_item_permissions import (
            SecurityDocumentApiTokensTokensItemPermissions,
        )

        d = dict(src_dict)
        database = d.pop("database")

        name = d.pop("name")

        permissions = SecurityDocumentApiTokensTokensItemPermissions.from_dict(d.pop("permissions"))

        token_hash = d.pop("tokenHash")

        created_at = d.pop("createdAt", UNSET)

        expired = d.pop("expired", UNSET)

        expires_at = d.pop("expiresAt", UNSET)

        token_suffix = d.pop("tokenSuffix", UNSET)

        security_document_api_tokens_tokens_item = cls(
            database=database,
            name=name,
            permissions=permissions,
            token_hash=token_hash,
            created_at=created_at,
            expired=expired,
            expires_at=expires_at,
            token_suffix=token_suffix,
        )

        security_document_api_tokens_tokens_item.additional_properties = d
        return security_document_api_tokens_tokens_item

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
