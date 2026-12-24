from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SupportPeerQueryRequest")


@_attrs_define
class SupportPeerQueryRequest:
    """A read-only query to run on other cluster nodes

    Attributes:
        database (str): The database name
        language (str): sql or opencypher
        statement (str): The statement (1 to 2000 characters)
        nodes (str | Unset): 'all' or the name of one cluster node (default all)
    """

    database: str
    language: str
    statement: str
    nodes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        database = self.database

        language = self.language

        statement = self.statement

        nodes = self.nodes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "database": database,
                "language": language,
                "statement": statement,
            }
        )
        if nodes is not UNSET:
            field_dict["nodes"] = nodes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        database = d.pop("database")

        language = d.pop("language")

        statement = d.pop("statement")

        nodes = d.pop("nodes", UNSET)

        support_peer_query_request = cls(
            database=database,
            language=language,
            statement=statement,
            nodes=nodes,
        )

        support_peer_query_request.additional_properties = d
        return support_peer_query_request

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
