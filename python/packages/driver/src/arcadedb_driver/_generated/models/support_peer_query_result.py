from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.support_peer_query_node import SupportPeerQueryNode


T = TypeVar("T", bound="SupportPeerQueryResult")


@_attrs_define
class SupportPeerQueryResult:
    """The query on every node asked

    Attributes:
        ha (bool): Whether this server has other members of a cluster to ask
        nodes (list[SupportPeerQueryNode]): One entry per node asked
    """

    ha: bool
    nodes: list[SupportPeerQueryNode]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ha = self.ha

        nodes = []
        for nodes_item_data in self.nodes:
            nodes_item = nodes_item_data.to_dict()
            nodes.append(nodes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ha": ha,
                "nodes": nodes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_peer_query_node import SupportPeerQueryNode

        d = dict(src_dict)
        ha = d.pop("ha")

        nodes = []
        _nodes = d.pop("nodes")
        for nodes_item_data in _nodes:
            nodes_item = SupportPeerQueryNode.from_dict(nodes_item_data)

            nodes.append(nodes_item)

        support_peer_query_result = cls(
            ha=ha,
            nodes=nodes,
        )

        support_peer_query_result.additional_properties = d
        return support_peer_query_result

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
