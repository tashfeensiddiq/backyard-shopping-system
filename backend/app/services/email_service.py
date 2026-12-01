
import os
import resend


def send_verification_email(to_email: str, code: str):
    api_key = os.getenv("RESEND_API_KEY")
    sender_email = os.getenv("EMAIL_FROM", "onboarding@resend.dev")

    if not api_key:
        raise RuntimeError("RESEND_API_KEY is missing.")

    resend.api_key = api_key

    params = {
        "from": sender_email,
        "to": [to_email],
        "subject": "Backyard Shopping | Email Verification",
        "html": f"""
            <h2>Welcome to Backyard Shopping!</h2>
            <p>Your email verification code is:</p>
            <h1>{code}</h1>
            <p>This code expires in 10 minutes.</p>
            <p>If you did not create an account, please ignore this email.</p>
        """
    }

    return resend.Emails.send(params)

def send_password_reset_email(to_email: str, code: str):
    api_key = os.getenv("RESEND_API_KEY")
    sender_email = os.getenv("EMAIL_FROM", "onboarding@resend.dev")

    if not api_key:
        raise RuntimeError("RESEND_API_KEY is missing.")

    resend.api_key = api_key

    params = {
        "from": sender_email,
        "to": [to_email],
        "subject": "Backyard Shopping | Password Reset",
        "html": f"""
            <h2>Password Reset Request</h2>
            <p>We received a request to reset your password.</p>
            <p>Your password reset code is:</p>
            <h1>{code}</h1>
            <p>This code expires in 10 minutes.</p>
            <p>If you did not request a password reset, please ignore this email.</p>
        """
    }

    return resend.Emails.send(params)