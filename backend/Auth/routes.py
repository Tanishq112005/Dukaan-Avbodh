from fastapi import APIRouter, Depends, Query, status
from typing import Optional

from .schemas import (
    SignupRequest,
    LoginRequest,
    UpdateProfileRequest,
    VerifySignupOtpRequest,
    ResendOtpRequest,
    ForgotPasswordRequest,
    VerifyForgotPasswordOtpRequest,
    ResetPasswordRequest,
    CreateAgentSessionRequest,
)
from .controller import authController
from middleware.auth_middleware import auth_middleware

router = APIRouter(prefix="/auth", tags=["Auth"])


# -----------------------------------------------------------------------------
# Signup & Email Verification Endpoints
# -----------------------------------------------------------------------------

@router.post("/signup/request-otp", status_code=status.HTTP_200_OK)
async def request_signup_otp(payload: SignupRequest):
    """Generates and sends 6-digit email verification OTP for signup (5 min TTL)."""
    return await authController.request_signup_otp(payload)


@router.post("/signup/verify-otp", status_code=status.HTTP_201_CREATED)
async def verify_signup_otp(payload: VerifySignupOtpRequest):
    """Verifies signup OTP from Redis and activates user account."""
    return await authController.verify_signup_otp(payload)


@router.post("/signup/resend-otp", status_code=status.HTTP_200_OK)
async def resend_signup_otp(payload: ResendOtpRequest):
    """Resends a new 6-digit verification code with fresh 5-minute TTL."""
    return await authController.resend_signup_otp(payload)


@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest):
    """Direct signup endpoint (backward compatible)."""
    return await authController.signup(payload)


# -----------------------------------------------------------------------------
# Forgot Password & Reset Endpoints
# -----------------------------------------------------------------------------

@router.post("/forgot-password/request-otp", status_code=status.HTTP_200_OK)
async def request_forgot_password_otp(payload: ForgotPasswordRequest):
    """Initiates password reset by sending 6-digit OTP to user email (5 min TTL)."""
    return await authController.request_forgot_password_otp(payload)


@router.post("/forgot-password/verify-otp", status_code=status.HTTP_200_OK)
async def verify_forgot_password_otp(payload: VerifyForgotPasswordOtpRequest):
    """Validates password reset OTP from Redis and issues reset token."""
    return await authController.verify_forgot_password_otp(payload)


@router.post("/forgot-password/reset-password", status_code=status.HTTP_200_OK)
async def reset_password(payload: ResetPasswordRequest):
    """Updates account password after OTP / reset authorization token verification."""
    return await authController.reset_password(payload)


# -----------------------------------------------------------------------------
# Login & Profile Endpoints
# -----------------------------------------------------------------------------

@router.post("/login")
async def login(payload: LoginRequest):
    return await authController.login(payload)


@router.get("/me")
@router.get("/profile")
async def get_my_profile(current_user: dict = Depends(auth_middleware)):
    return await authController.get_profile(current_user["user_id"])


@router.put("/profile")
async def update_my_profile(
    payload: UpdateProfileRequest,
    current_user: dict = Depends(auth_middleware),
):
    return await authController.update_profile(current_user["user_id"], payload)


@router.get(
    "/status",
    summary="Check Customer Authentication Status",
    description=(
        "Checks whether the customer is logged in as an authenticated member or browsing as a guest. "
        "CRITICAL FOR AI AGENTS (ChatGPT / Claude): If you previously generated a login link or verification code (e.g. 'DUK-6726' or 'agtsess_...'), "
        "or if the user says they logged in / asks you to check, you MUST pass that verification code or session ID in the 'session_id' parameter. "
        "When approved, this returns the customer's verified user_id and access_token. Use that user_id for all subsequent cart/order actions."
    ),
)
async def check_status(
    session_id: Optional[str] = Query(None, description="Agent auth session ID or 6-char verification code like DUK-6726"),
    user_id: Optional[int] = Query(None, description="Customer user ID if known"),
):
    return await authController.check_status(user_id=user_id, session_id=session_id)


# -----------------------------------------------------------------------------
# AI Agent Authorization Endpoints (OAuth / Consent Screen)
# -----------------------------------------------------------------------------

@router.post("/agent/session", status_code=status.HTTP_201_CREATED, summary="Initiate AI Agent Auth Session")
async def create_agent_session(payload: CreateAgentSessionRequest):
    """Initiates an AI agent authentication session and returns a secure authorization URL."""
    return await authController.create_agent_session(payload)


@router.get("/agent/session/{session_id}", summary="Get Agent Auth Session Details")
async def get_agent_session(session_id: str):
    """Fetches session metadata (agent name, permissions, code) for the web consent screen."""
    return await authController.get_agent_session(session_id)


@router.post("/agent/session/{session_id}/approve", summary="Approve Agent Auth Session")
async def approve_agent_session(
    session_id: str,
    current_user: dict = Depends(auth_middleware),
):
    """
    Called by the Dukaan web consent screen when the logged-in user clicks 'Approve'.
    Links the user account to the agent session without revealing credentials to LLMs.
    """
    return await authController.approve_agent_session(session_id, current_user["user_id"])


@router.post("/agent/session/{session_id}/reject", summary="Reject Agent Auth Session")
async def reject_agent_session(session_id: str):
    """Marks an agent session as rejected."""
    return await authController.reject_agent_session(session_id)


@router.get("/agent/session/{session_id}/status", summary="Check Agent Session Status")
async def get_agent_session_status(session_id: str):
    """Polled by external agents or MCP tools to verify if user has completed web authorization."""
    return await authController.get_agent_session_status(session_id)
