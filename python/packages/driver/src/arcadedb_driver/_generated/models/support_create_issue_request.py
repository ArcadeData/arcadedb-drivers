from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SupportCreateIssueRequest")


@_attrs_define
class SupportCreateIssueRequest:
    """A support issue

    Attributes:
        title (str): 1 to 200 characters
        body (str | Unset): At most 20000 characters
        kind (str | Unset): bug, question, performance or other, optional
        preview_id (str | Unset): Preview whose files are attached, optional
        screenshots (list[str] | Unset): Ids of held screenshots (at most 5) to attach, optional
        severity (str | Unset): S1, S2, S3 or S4 (default S3)
    """

    title: str
    body: str | Unset = UNSET
    kind: str | Unset = UNSET
    preview_id: str | Unset = UNSET
    screenshots: list[str] | Unset = UNSET
    severity: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        body = self.body

        kind = self.kind

        preview_id = self.preview_id

        screenshots: list[str] | Unset = UNSET
        if not isinstance(self.screenshots, Unset):
            screenshots = self.screenshots

        severity = self.severity

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
            }
        )
        if body is not UNSET:
            field_dict["body"] = body
        if kind is not UNSET:
            field_dict["kind"] = kind
        if preview_id is not UNSET:
            field_dict["previewId"] = preview_id
        if screenshots is not UNSET:
            field_dict["screenshots"] = screenshots
        if severity is not UNSET:
            field_dict["severity"] = severity

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        body = d.pop("body", UNSET)

        kind = d.pop("kind", UNSET)

        preview_id = d.pop("previewId", UNSET)

        screenshots = cast(list[str], d.pop("screenshots", UNSET))

        severity = d.pop("severity", UNSET)

        support_create_issue_request = cls(
            title=title,
            body=body,
            kind=kind,
            preview_id=preview_id,
            screenshots=screenshots,
            severity=severity,
        )

        support_create_issue_request.additional_properties = d
        return support_create_issue_request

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
