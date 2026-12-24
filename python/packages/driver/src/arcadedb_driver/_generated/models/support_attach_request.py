from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SupportAttachRequest")


@_attrs_define
class SupportAttachRequest:
    """What to send to the issue: a preview, screenshots or both

    Attributes:
        preview_id (str | Unset): Identifier returned by the preview; optional with screenshots
        screenshots (list[str] | Unset): Ids of held screenshots (at most 5); optional with a preview
    """

    preview_id: str | Unset = UNSET
    screenshots: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        preview_id = self.preview_id

        screenshots: list[str] | Unset = UNSET
        if not isinstance(self.screenshots, Unset):
            screenshots = self.screenshots

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if preview_id is not UNSET:
            field_dict["previewId"] = preview_id
        if screenshots is not UNSET:
            field_dict["screenshots"] = screenshots

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        preview_id = d.pop("previewId", UNSET)

        screenshots = cast(list[str], d.pop("screenshots", UNSET))

        support_attach_request = cls(
            preview_id=preview_id,
            screenshots=screenshots,
        )

        support_attach_request.additional_properties = d
        return support_attach_request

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
