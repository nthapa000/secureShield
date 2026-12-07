"""Identity request and response models (MAIN_PLAN 9.2)."""

from app.shared.api_model import ApiModel


class RegisterRequest(ApiModel):
    """Registration body; unknown fields (such as a role) are ignored on purpose."""

    full_name: str = ""
    dob: str = ""
    mobile: str = ""
    email: str = ""
    pan: str = ""
    pin_code: str = ""
    password: str = ""
    confirm_password: str | None = None
    consent_terms: bool = False
    consent_kyc: bool = False
    consent_renewal_reminders: bool = False


class LoginRequest(ApiModel):
    """Login body: email or mobile plus password."""

    login: str
    password: str


class OtpVerifyRequest(ApiModel):
    """Body of the OTP verify route."""

    code: str
