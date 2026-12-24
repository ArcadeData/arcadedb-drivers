from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.support_answer_request_result_columns_item import SupportAnswerRequestResultColumnsItem
    from ..models.support_answer_request_result_masked import SupportAnswerRequestResultMasked


T = TypeVar("T", bound="SupportAnswerRequestResult")


@_attrs_define
class SupportAnswerRequestResult:
    """answered only: the rows of the query. Masked values are replaced before they are sent; either result or text, not
    both

        Attributes:
            columns (list[SupportAnswerRequestResultColumnsItem] | Unset): The columns, in the order of the values of a row
            masked (SupportAnswerRequestResultMasked | Unset): What was masked
            rows (list[list[Any]] | Unset): The rows
            truncated (bool | Unset): Whether the query had more rows than are sent
    """

    columns: list[SupportAnswerRequestResultColumnsItem] | Unset = UNSET
    masked: SupportAnswerRequestResultMasked | Unset = UNSET
    rows: list[list[Any]] | Unset = UNSET
    truncated: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        columns: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.columns, Unset):
            columns = []
            for columns_item_data in self.columns:
                columns_item = columns_item_data.to_dict()
                columns.append(columns_item)

        masked: dict[str, Any] | Unset = UNSET
        if not isinstance(self.masked, Unset):
            masked = self.masked.to_dict()

        rows: list[list[Any]] | Unset = UNSET
        if not isinstance(self.rows, Unset):
            rows = []
            for rows_item_data in self.rows:
                rows_item = rows_item_data

                rows.append(rows_item)

        truncated = self.truncated

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if columns is not UNSET:
            field_dict["columns"] = columns
        if masked is not UNSET:
            field_dict["masked"] = masked
        if rows is not UNSET:
            field_dict["rows"] = rows
        if truncated is not UNSET:
            field_dict["truncated"] = truncated

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_answer_request_result_columns_item import SupportAnswerRequestResultColumnsItem
        from ..models.support_answer_request_result_masked import SupportAnswerRequestResultMasked

        d = dict(src_dict)
        _columns = d.pop("columns", UNSET)
        columns: list[SupportAnswerRequestResultColumnsItem] | Unset = UNSET
        if _columns is not UNSET:
            columns = []
            for columns_item_data in _columns:
                columns_item = SupportAnswerRequestResultColumnsItem.from_dict(columns_item_data)

                columns.append(columns_item)

        _masked = d.pop("masked", UNSET)
        masked: SupportAnswerRequestResultMasked | Unset
        if isinstance(_masked, Unset):
            masked = UNSET
        else:
            masked = SupportAnswerRequestResultMasked.from_dict(_masked)

        _rows = d.pop("rows", UNSET)
        rows: list[list[Any]] | Unset = UNSET
        if _rows is not UNSET:
            rows = []
            for rows_item_data in _rows:
                rows_item = cast(list[Any], rows_item_data)

                rows.append(rows_item)

        truncated = d.pop("truncated", UNSET)

        support_answer_request_result = cls(
            columns=columns,
            masked=masked,
            rows=rows,
            truncated=truncated,
        )

        support_answer_request_result.additional_properties = d
        return support_answer_request_result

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
