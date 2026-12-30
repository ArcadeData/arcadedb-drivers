from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.security_document_groups_databases_additional_property_groups_additional_property_types import (
        SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalPropertyTypes,
    )


T = TypeVar("T", bound="SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalProperty")


@_attrs_define
class SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalProperty:
    """One group's permissions on one database, as stored. A member that is absent has its default

    Attributes:
        access (list[str] | Unset): Server-level rights the group grants. Empty when it grants none
        read_timeout (int | Unset): Maximum milliseconds a member's read may take. -1 for no limit Example: -1.
        result_set_limit (int | Unset): Maximum rows a member of this group may read in one result. -1 for no limit
            Example: -1.
        types (SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalPropertyTypes | Unset): Per-type
            permissions, keyed by type name. '*' is a legal key and covers every type. An open map because the keys are the
            schema's own type names.
    """

    access: list[str] | Unset = UNSET
    read_timeout: int | Unset = UNSET
    result_set_limit: int | Unset = UNSET
    types: SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalPropertyTypes | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        access: list[str] | Unset = UNSET
        if not isinstance(self.access, Unset):
            access = self.access

        read_timeout = self.read_timeout

        result_set_limit = self.result_set_limit

        types: dict[str, Any] | Unset = UNSET
        if not isinstance(self.types, Unset):
            types = self.types.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if access is not UNSET:
            field_dict["access"] = access
        if read_timeout is not UNSET:
            field_dict["readTimeout"] = read_timeout
        if result_set_limit is not UNSET:
            field_dict["resultSetLimit"] = result_set_limit
        if types is not UNSET:
            field_dict["types"] = types

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.security_document_groups_databases_additional_property_groups_additional_property_types import (
            SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalPropertyTypes,
        )

        d = dict(src_dict)
        access = cast(list[str], d.pop("access", UNSET))

        read_timeout = d.pop("readTimeout", UNSET)

        result_set_limit = d.pop("resultSetLimit", UNSET)

        _types = d.pop("types", UNSET)
        types: SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalPropertyTypes | Unset
        if isinstance(_types, Unset):
            types = UNSET
        else:
            types = SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalPropertyTypes.from_dict(_types)

        security_document_groups_databases_additional_property_groups_additional_property = cls(
            access=access,
            read_timeout=read_timeout,
            result_set_limit=result_set_limit,
            types=types,
        )

        security_document_groups_databases_additional_property_groups_additional_property.additional_properties = d
        return security_document_groups_databases_additional_property_groups_additional_property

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
