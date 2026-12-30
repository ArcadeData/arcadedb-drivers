from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.security_document_api_tokens_tokens_item import SecurityDocumentApiTokensTokensItem


T = TypeVar("T", bound="SecurityDocumentApiTokens")


@_attrs_define
class SecurityDocumentApiTokens:
    """The API token document as stored

    Attributes:
        tokens (list[SecurityDocumentApiTokensTokensItem]): The tokens, by their hash. A plaintext token is refused by
            the import
        version (int | Unset): Schema version of the API token document
    """

    tokens: list[SecurityDocumentApiTokensTokensItem]
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tokens = []
        for tokens_item_data in self.tokens:
            tokens_item = tokens_item_data.to_dict()
            tokens.append(tokens_item)

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tokens": tokens,
            }
        )
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.security_document_api_tokens_tokens_item import SecurityDocumentApiTokensTokensItem

        d = dict(src_dict)
        tokens = []
        _tokens = d.pop("tokens")
        for tokens_item_data in _tokens:
            tokens_item = SecurityDocumentApiTokensTokensItem.from_dict(tokens_item_data)

            tokens.append(tokens_item)

        version = d.pop("version", UNSET)

        security_document_api_tokens = cls(
            tokens=tokens,
            version=version,
        )

        security_document_api_tokens.additional_properties = d
        return security_document_api_tokens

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
