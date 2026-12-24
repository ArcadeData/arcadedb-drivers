from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SupportConnectCode")


@_attrs_define
class SupportConnectCode:
    """The code to approve in the portal

    Attributes:
        expires_in (int): Seconds before the code expires
        user_code (str): The code to compare with the one the portal shows
        verify_url (str): The portal page where the code is approved
    """

    expires_in: int
    user_code: str
    verify_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        expires_in = self.expires_in

        user_code = self.user_code

        verify_url = self.verify_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "expiresIn": expires_in,
                "userCode": user_code,
                "verifyUrl": verify_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        expires_in = d.pop("expiresIn")

        user_code = d.pop("userCode")

        verify_url = d.pop("verifyUrl")

        support_connect_code = cls(
            expires_in=expires_in,
            user_code=user_code,
            verify_url=verify_url,
        )

        support_connect_code.additional_properties = d
        return support_connect_code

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
