from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.security_document_groups_databases_additional_property_groups import (
        SecurityDocumentGroupsDatabasesAdditionalPropertyGroups,
    )


T = TypeVar("T", bound="SecurityDocumentGroupsDatabasesAdditionalProperty")


@_attrs_define
class SecurityDocumentGroupsDatabasesAdditionalProperty:
    """One database's groups

    Attributes:
        groups (SecurityDocumentGroupsDatabasesAdditionalPropertyGroups | Unset): The database's groups, keyed by group
            name
    """

    groups: SecurityDocumentGroupsDatabasesAdditionalPropertyGroups | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        groups: dict[str, Any] | Unset = UNSET
        if not isinstance(self.groups, Unset):
            groups = self.groups.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if groups is not UNSET:
            field_dict["groups"] = groups

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.security_document_groups_databases_additional_property_groups import (
            SecurityDocumentGroupsDatabasesAdditionalPropertyGroups,
        )

        d = dict(src_dict)
        _groups = d.pop("groups", UNSET)
        groups: SecurityDocumentGroupsDatabasesAdditionalPropertyGroups | Unset
        if isinstance(_groups, Unset):
            groups = UNSET
        else:
            groups = SecurityDocumentGroupsDatabasesAdditionalPropertyGroups.from_dict(_groups)

        security_document_groups_databases_additional_property = cls(
            groups=groups,
        )

        security_document_groups_databases_additional_property.additional_properties = d
        return security_document_groups_databases_additional_property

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
