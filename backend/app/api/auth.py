
import hmac
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.user import User

from app.schemas.auth import (
    RegisterRequest,
    VerifyEmailRequest,
    LoginRequest,
    TokenResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.services.email_service import (
    send_verification_email,
    send_password_reset_email,
)
from app.api.profile import get_current_user
router = APIRouter(prefix="/auth", tags=["Authentication"])


# ==========================================
# DATABASE DEPENDENCY
# ==========================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==========================================
# REGISTER
# ==========================================

@router.post("/register")
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db)
):
    email = request.email.lower().strip()

    # Check whether the email already exists
    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email is already registered."
        )

    # Generate a 6-digit verification code
    verification_code = f"{secrets.randbelow(1000000):06d}"

    # Create new user
    user = User(
        name=request.name.strip(),
        email=email,
        password_hash=hash_password(request.password),
        is_verified=False,
        verification_code=verification_code,
        verification_expires_at=datetime.utcnow() + timedelta(minutes=10),
    )

    # Send verification email
    try:
        send_verification_email(
             to_email=email,
             code=verification_code
        )
    except Exception as e:
        print(f"Email sending failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Unable to send verification email. Please try again later."
        )

    # Save user after successful email delivery
    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Unable to complete registration. Please try again."
        )

    return {
        "message": "Registration successful. Please check your email for the verification code.",
        "email": email
    }


# ==========================================
# VERIFY EMAIL
# ==========================================

@router.post("/verify-email")
def verify_email(
    request: VerifyEmailRequest,
    db: Session = Depends(get_db)
):
    email = request.email.lower().strip()

    # Find user
    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    # Check verification status
    if user.is_verified:
        return {
            "message": "Email is already verified."
        }

    # Check whether a verification code exists
    if not user.verification_code:
        raise HTTPException(
            status_code=400,
            detail="No verification code available."
        )

    # Check expiration timestamp
    if not user.verification_expires_at:
        raise HTTPException(
            status_code=400,
            detail="Verification expiration is missing."
        )

    # Check expiration
    if datetime.utcnow() > user.verification_expires_at:
        raise HTTPException(
            status_code=400,
            detail="Verification code expired. Please register again."
        )

    # Validate verification code
    if request.code != user.verification_code:
        raise HTTPException(
            status_code=400,
            detail="Invalid verification code."
        )

    # Mark user as verified
    user.is_verified = True
    user.verification_code = None
    user.verification_expires_at = None

    db.commit()

    return {
        "message": "Email verified successfully."
    }


# ==========================================
# LOGIN
# ==========================================

@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    email = request.email.lower().strip()

    # Find user
    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    # Verify password
    if not verify_password(
        request.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    # Require email verification
    if not user.is_verified:
        raise HTTPException(
            status_code=403,
            detail="Please verify your email before logging in."
        )

    # Generate JWT token
    access_token = create_access_token(user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "is_verified": user.is_verified
        }
    }
# ==========================================
# CHANGE PASSWORD
# ==========================================

@router.post("/change-password")
def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.id == current_user.id
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if not verify_password(request.current_password, user.password_hash):
        raise HTTPException(
            status_code=400,
            detail="Current password is incorrect."
        )

    if request.current_password == request.new_password:
        raise HTTPException(
            status_code=400,
            detail="New password must be different from your current password."
        )

    user.password_hash = hash_password(request.new_password)

    db.commit()

    return {"message": "Password changed successfully."}


# ==========================================
# FORGOT PASSWORD
# ==========================================

@router.post("/forgot-password")
def forgot_password(
    request: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    email = request.email.lower().strip()

    user = db.query(User).filter(
        User.email == email,
        User.is_verified == True
    ).first()

    # Always return the same message to avoid revealing registered emails.
    if user:
        code = f"{secrets.randbelow(1000000):06d}"

        user.reset_password_code = code
        user.reset_password_expires_at = datetime.utcnow() + timedelta(minutes=10)

        db.commit()

        try:
            send_password_reset_email(
                to_email=email,
                code=code
            )
        except Exception as e:
            print(f"Password reset email failed: {e}")

            user.reset_password_code = None
            user.reset_password_expires_at = None
            db.commit()

    return {
        "message": "If your verified account exists, a password reset code has been sent."
    }


# ==========================================
# RESET PASSWORD
# ==========================================

@router.post("/reset-password")
def reset_password(
    request: ResetPasswordRequest,
    db: Session = Depends(get_db)
):
    email = request.email.lower().strip()

    user = db.query(User).filter(
        User.email == email,
        User.is_verified == True
    ).first()

    if not user or not user.reset_password_code:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired password reset code."
        )

    if not user.reset_password_expires_at:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired password reset code."
        )

    if datetime.utcnow() > user.reset_password_expires_at:
        user.reset_password_code = None
        user.reset_password_expires_at = None
        db.commit()

        raise HTTPException(
            status_code=400,
            detail="Password reset code has expired. Please request a new one."
        )

    if not hmac.compare_digest(request.code, user.reset_password_code):
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired password reset code."
        )

    user.password_hash = hash_password(request.new_password)
    user.reset_password_code = None
    user.reset_password_expires_at = None

    db.commit()

    return {"message": "Password reset successfully. You can now log in."}