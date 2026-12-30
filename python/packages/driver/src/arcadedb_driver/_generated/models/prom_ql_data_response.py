from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.prom_ql_data_response_status import PromQLDataResponseStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.prom_ql_data_response_data import PromQLDataResponseData


T = TypeVar("T", bound="PromQLDataResponse")


@_attrs_define
class PromQLDataResponse:
    """Prometheus query response

    Attributes:
        data (PromQLDataResponseData): Evaluation result
        status (PromQLDataResponseStatus): Always 'success' on a 200. The error envelope carries 'error' here instead
        truncated (bool | Unset): Present, and true, when the 'resultSetLimit' of the user's groups cut the answer
        warnings (list[str] | Unset): Present when the answer was cut, and says why
    """

    data: PromQLDataResponseData
    status: PromQLDataResponseStatus
    truncated: bool | Unset = UNSET
    warnings: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        status = self.status.value

        truncated = self.truncated

        warnings: list[str] | Unset = UNSET
        if not isinstance(self.warnings, Unset):
            warnings = self.warnings

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "status": status,
            }
        )
        if truncated is not UNSET:
            field_dict["truncated"] = truncated
        if warnings is not UNSET:
            field_dict["warnings"] = warnings

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.prom_ql_data_response_data import PromQLDataResponseData

        d = dict(src_dict)
        data = PromQLDataResponseData.from_dict(d.pop("data"))

        status = PromQLDataResponseStatus(d.pop("status"))

        truncated = d.pop("truncated", UNSET)

        warnings = cast(list[str], d.pop("warnings", UNSET))

        prom_ql_data_response = cls(
            data=data,
            status=status,
            truncated=truncated,
            warnings=warnings,
        )

        prom_ql_data_response.additional_properties = d
        return prom_ql_data_response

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
