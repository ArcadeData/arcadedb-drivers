from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.security_document_users_item_databases import SecurityDocumentUsersItemDatabases


T = TypeVar("T", bound="SecurityDocumentUsersItem")


@_attrs_define
class SecurityDocumentUsersItem:
    """One server user, as stored

    Attributes:
        name (str): User name
        databases (SecurityDocumentUsersItemDatabases | Unset): Database assignments, keyed by database name. '*' means
            every database
        password (str | Unset): The password hash. A plaintext password is refused by the import
    """

    name: str
    databases: SecurityDocumentUsersItemDatabases | Unset = UNSET
    password: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        databases: dict[str, Any] | Unset = UNSET
        if not isinstance(self.databases, Unset):
            databases = self.databases.to_dict()

        password = self.password

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if databases is not UNSET:
            field_dict["databases"] = databases
        if password is not UNSET:
            field_dict["password"] = password

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.security_document_users_item_databases import SecurityDocumentUsersItemDatabases

        d = dict(src_dict)
        name = d.pop("name")

        _databases = d.pop("databases", UNSET)
        databases: SecurityDocumentUsersItemDatabases | Unset
        if isinstance(_databases, Unset):
            databases = UNSET
        else:
            databases = SecurityDocumentUsersItemDatabases.from_dict(_databases)

        password = d.pop("password", UNSET)

        security_document_users_item = cls(
            name=name,
            databases=databases,
            password=password,
        )

        security_document_users_item.additional_properties = d
        return security_document_users_item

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
