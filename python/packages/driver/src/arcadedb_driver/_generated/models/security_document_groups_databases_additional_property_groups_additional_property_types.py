from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalPropertyTypes")


@_attrs_define
class SecurityDocumentGroupsDatabasesAdditionalPropertyGroupsAdditionalPropertyTypes:
    """Per-type permissions, keyed by type name. '*' is a legal key and covers every type. An open map because the keys are
    the schema's own type names.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        security_document_groups_databases_additional_property_groups_additional_property_types = cls()

        security_document_groups_databases_additional_property_groups_additional_property_types.additional_properties = d
        return security_document_groups_databases_additional_property_groups_additional_property_types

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
