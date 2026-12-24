from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.support_connect_status_error import SupportConnectStatusError
    from ..models.support_connect_status_registration import SupportConnectStatusRegistration


T = TypeVar("T", bound="SupportConnectStatus")


@_attrs_define
class SupportConnectStatus:
    """The state of the last connection to the portal

    Attributes:
        status (str): none, pending, connected, expired, denied, error or cancelled
        error (SupportConnectStatusError | Unset): Why the connection failed
        expires_on (int | Unset): pending only: when the code expires, in milliseconds since the epoch
        registration (SupportConnectStatusRegistration | Unset): The outcome of registering the installation
        user_code (str | Unset): pending only: the code to approve
        verify_url (str | Unset): pending only: the portal page where the code is approved
        workspace_name (str | Unset): The workspace the server was connected to
    """

    status: str
    error: SupportConnectStatusError | Unset = UNSET
    expires_on: int | Unset = UNSET
    registration: SupportConnectStatusRegistration | Unset = UNSET
    user_code: str | Unset = UNSET
    verify_url: str | Unset = UNSET
    workspace_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status

        error: dict[str, Any] | Unset = UNSET
        if not isinstance(self.error, Unset):
            error = self.error.to_dict()

        expires_on = self.expires_on

        registration: dict[str, Any] | Unset = UNSET
        if not isinstance(self.registration, Unset):
            registration = self.registration.to_dict()

        user_code = self.user_code

        verify_url = self.verify_url

        workspace_name = self.workspace_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error
        if expires_on is not UNSET:
            field_dict["expiresOn"] = expires_on
        if registration is not UNSET:
            field_dict["registration"] = registration
        if user_code is not UNSET:
            field_dict["userCode"] = user_code
        if verify_url is not UNSET:
            field_dict["verifyUrl"] = verify_url
        if workspace_name is not UNSET:
            field_dict["workspaceName"] = workspace_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_connect_status_error import SupportConnectStatusError
        from ..models.support_connect_status_registration import SupportConnectStatusRegistration

        d = dict(src_dict)
        status = d.pop("status")

        _error = d.pop("error", UNSET)
        error: SupportConnectStatusError | Unset
        if isinstance(_error, Unset):
            error = UNSET
        else:
            error = SupportConnectStatusError.from_dict(_error)

        expires_on = d.pop("expiresOn", UNSET)

        _registration = d.pop("registration", UNSET)
        registration: SupportConnectStatusRegistration | Unset
        if isinstance(_registration, Unset):
            registration = UNSET
        else:
            registration = SupportConnectStatusRegistration.from_dict(_registration)

        user_code = d.pop("userCode", UNSET)

        verify_url = d.pop("verifyUrl", UNSET)

        workspace_name = d.pop("workspaceName", UNSET)

        support_connect_status = cls(
            status=status,
            error=error,
            expires_on=expires_on,
            registration=registration,
            user_code=user_code,
            verify_url=verify_url,
            workspace_name=workspace_name,
        )

        support_connect_status.additional_properties = d
        return support_connect_status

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
