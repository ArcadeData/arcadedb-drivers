from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SecurityImportIncomplete")


@_attrs_define
class SecurityImportIncomplete:
    """An import that did not complete. The three lists name the documents, each one of 'groups', 'users' and 'API tokens'.
    They are absent when the request was refused before the import started.

        Attributes:
            error (str): What failed
            applied (list[str] | Unset): The documents in force
            detail (str | Unset): The lists below and the reason, as one sentence
            exception (str | Unset): Class name of the server-side exception
            not_applied (list[str] | Unset): The documents that did not change
            unconfirmed (list[str] | Unset): The documents whose replication got no answer, or whose file could not be
                saved: they may be applied, or be applied later
    """

    error: str
    applied: list[str] | Unset = UNSET
    detail: str | Unset = UNSET
    exception: str | Unset = UNSET
    not_applied: list[str] | Unset = UNSET
    unconfirmed: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        error = self.error

        applied: list[str] | Unset = UNSET
        if not isinstance(self.applied, Unset):
            applied = self.applied

        detail = self.detail

        exception = self.exception

        not_applied: list[str] | Unset = UNSET
        if not isinstance(self.not_applied, Unset):
            not_applied = self.not_applied

        unconfirmed: list[str] | Unset = UNSET
        if not isinstance(self.unconfirmed, Unset):
            unconfirmed = self.unconfirmed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "error": error,
            }
        )
        if applied is not UNSET:
            field_dict["applied"] = applied
        if detail is not UNSET:
            field_dict["detail"] = detail
        if exception is not UNSET:
            field_dict["exception"] = exception
        if not_applied is not UNSET:
            field_dict["notApplied"] = not_applied
        if unconfirmed is not UNSET:
            field_dict["unconfirmed"] = unconfirmed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        error = d.pop("error")

        applied = cast(list[str], d.pop("applied", UNSET))

        detail = d.pop("detail", UNSET)

        exception = d.pop("exception", UNSET)

        not_applied = cast(list[str], d.pop("notApplied", UNSET))

        unconfirmed = cast(list[str], d.pop("unconfirmed", UNSET))

        security_import_incomplete = cls(
            error=error,
            applied=applied,
            detail=detail,
            exception=exception,
            not_applied=not_applied,
            unconfirmed=unconfirmed,
        )

        security_import_incomplete.additional_properties = d
        return security_import_incomplete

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
