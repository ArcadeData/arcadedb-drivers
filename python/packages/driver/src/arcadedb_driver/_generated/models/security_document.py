from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.security_document_api_tokens import SecurityDocumentApiTokens
    from ..models.security_document_groups import SecurityDocumentGroups
    from ..models.security_document_users_item import SecurityDocumentUsersItem


T = TypeVar("T", bound="SecurityDocument")


@_attrs_define
class SecurityDocument:
    """The users, groups and API tokens of a server, as the export returns them and the import takes them. It carries the
    password hashes: keep it like a password.

        Attributes:
            api_tokens (SecurityDocumentApiTokens): The API token document as stored
            groups (SecurityDocumentGroups): The group document as stored
            users (list[SecurityDocumentUsersItem]): Every user, root included
            version (int): Version of this document
    """

    api_tokens: SecurityDocumentApiTokens
    groups: SecurityDocumentGroups
    users: list[SecurityDocumentUsersItem]
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        api_tokens = self.api_tokens.to_dict()

        groups = self.groups.to_dict()

        users = []
        for users_item_data in self.users:
            users_item = users_item_data.to_dict()
            users.append(users_item)

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "apiTokens": api_tokens,
                "groups": groups,
                "users": users,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.security_document_api_tokens import SecurityDocumentApiTokens
        from ..models.security_document_groups import SecurityDocumentGroups
        from ..models.security_document_users_item import SecurityDocumentUsersItem

        d = dict(src_dict)
        api_tokens = SecurityDocumentApiTokens.from_dict(d.pop("apiTokens"))

        groups = SecurityDocumentGroups.from_dict(d.pop("groups"))

        users = []
        _users = d.pop("users")
        for users_item_data in _users:
            users_item = SecurityDocumentUsersItem.from_dict(users_item_data)

            users.append(users_item)

        version = d.pop("version")

        security_document = cls(
            api_tokens=api_tokens,
            groups=groups,
            users=users,
            version=version,
        )

        security_document.additional_properties = d
        return security_document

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
