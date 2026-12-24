from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SupportAnswerRequestResultMasked")


@_attrs_define
class SupportAnswerRequestResultMasked:
    """What was masked

    Attributes:
        cells (list[list[int]] | Unset): Cells masked one by one
        columns (list[str] | Unset): Columns masked whole
        mode (str | Unset): redact or hash
    """

    cells: list[list[int]] | Unset = UNSET
    columns: list[str] | Unset = UNSET
    mode: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cells: list[list[int]] | Unset = UNSET
        if not isinstance(self.cells, Unset):
            cells = []
            for cells_item_data in self.cells:
                cells_item = cells_item_data

                cells.append(cells_item)

        columns: list[str] | Unset = UNSET
        if not isinstance(self.columns, Unset):
            columns = self.columns

        mode = self.mode

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if cells is not UNSET:
            field_dict["cells"] = cells
        if columns is not UNSET:
            field_dict["columns"] = columns
        if mode is not UNSET:
            field_dict["mode"] = mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _cells = d.pop("cells", UNSET)
        cells: list[list[int]] | Unset = UNSET
        if _cells is not UNSET:
            cells = []
            for cells_item_data in _cells:
                cells_item = cast(list[int], cells_item_data)

                cells.append(cells_item)

        columns = cast(list[str], d.pop("columns", UNSET))

        mode = d.pop("mode", UNSET)

        support_answer_request_result_masked = cls(
            cells=cells,
            columns=columns,
            mode=mode,
        )

        support_answer_request_result_masked.additional_properties = d
        return support_answer_request_result_masked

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
