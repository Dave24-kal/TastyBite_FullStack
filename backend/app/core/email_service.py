"""
Email service for sending password reset and notification emails.

Uses SMTP with TLS encryption for secure email delivery.
"""

import html
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import (
    SMTP_HOST,
    SMTP_PORT,
    SMTP_USER,
    SMTP_PASSWORD,
    SMTP_FROM_EMAIL,
    SMTP_FROM_NAME,
    APP_URL,
)

SMTP_TIMEOUT_SECONDS = 15


def _print_token_fallback(email: str, token: str, reason: str) -> None:
    """DEVELOPMENT fallback: show the token in the server console."""
    print(f"\n{'=' * 60}")
    print(f"PASSWORD RESET TOKEN (EMAIL NOT SENT: {reason})")
    print(f"{'=' * 60}")
    print(f"Email:   {email}")
    print(f"Token:   {token}")
    print("Expires: in 30 minutes")
    print(f"{'=' * 60}\n")


def send_password_reset_email(email: str, token: str) -> bool:
    """
    Send a password reset email containing the reset token and link.

    Never raises. If the email can't be sent, the token is printed to the
    console instead.

    Returns:
        True if email was sent successfully, False otherwise
    """

    # Check if SMTP is configured
    if not SMTP_HOST or not SMTP_USER or not SMTP_PASSWORD or not SMTP_FROM_EMAIL:
        _print_token_fallback(email, token, "SMTP not configured in .env")
        return False
    
    # Create reset link
    reset_link = f"{APP_URL}/reset-password?token={token}"
    
    # Create email message
    subject = "Reset Your TastyBite Password"
    
    # HTML email template
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
            }}
            .container {{
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background-color: #FF6B00;
                color: white;
                padding: 20px;
                text-align: center;
                border-radius: 8px 8px 0 0;
            }}
            .content {{
                background-color: #f8f8f8;
                padding: 30px;
                border-radius: 0 0 8px 8px;
            }}
            .button {{
                display: inline-block;
                background-color: #FF6B00;
                color: white;
                padding: 12px 30px;
                text-decoration: none;
                border-radius: 6px;
                margin: 20px 0;
            }}
            .footer {{
                text-align: center;
                margin-top: 20px;
                font-size: 12px;
                color: #666;
            }}
            .token {{
                background-color: #e9ecef;
                padding: 10px;
                border-radius: 4px;
                font-family: monospace;
                word-break: break-all;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🍽️ TastyBite</h1>
            </div>
            <div class="content">
                <h2>Password Reset Request</h2>
                <p>Hello,</p>
                <p>We received a request to reset your TastyBite account password.</p>
                <p>Click the button below to reset your password:</p>
                
                <div style="text-align: center;">
                    <a href="{reset_link}" class="button">Reset Password</a>
                </div>
                
                <p>Or open the TastyBite app, go to <strong>Forgot Password &rarr; Enter Token Manually</strong>, and paste this reset token:</p>
                <div class="token">{token}</div>
                
                <p><strong>This link will expire in 30 minutes.</strong></p>
                
                <p>If you didn't request a password reset, you can safely ignore this email.</p>
                
                <p>Best regards,<br>The TastyBite Team</p>
            </div>
            <div class="footer">
                <p>This is an automated email. Please do not reply.</p>
                <p>© 2026 TastyBite. All rights reserved.</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    # Plain text fallback
    text_body = f"""
    Password Reset Request
    
    Hello,
    
    We received a request to reset your TastyBite account password.
    
    Click the link below to reset your password:
    {reset_link}

    Or open the TastyBite app, go to Forgot Password -> Enter Token Manually,
    and paste this reset token:
    {token}

    This link will expire in 30 minutes.
    
    If you didn't request a password reset, you can safely ignore this email.
    
    Best regards,
    The TastyBite Team
    
    ---
    This is an automated email. Please do not reply.
    """
    
    try:
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL}>"
        msg['To'] = email
        
        # Attach both plain text and HTML versions
        part1 = MIMEText(text_body, 'plain')
        part2 = MIMEText(html_body, 'html')
        
        msg.attach(part1)
        msg.attach(part2)
        
        # Connect to SMTP server and send
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT_SECONDS) as server:
            server.starttls()  # Enable TLS encryption
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)

        print(f"✅ Password reset email sent to {email}")
        return True

    except smtplib.SMTPAuthenticationError as e:
        print(f"❌ SMTP login rejected: {e}")
        print(
            "   Gmail needs an App Password (2-Step Verification on, then "
            "https://myaccount.google.com/apppasswords), not your normal password."
        )
        _print_token_fallback(email, token, "SMTP authentication failed")
        return False

    except Exception as e:
        print(f"❌ Failed to send email to {email}: {e!r}")
        _print_token_fallback(email, token, type(e).__name__)
        return False


def send_welcome_email(email: str, full_name: str) -> bool:
    """
    Send a welcome email to a new user. Never raises.
    
    Args:
        email: Recipient's email address
        full_name: User's full name
    
    Returns:
        True if email was sent successfully, False otherwise
    """
    
    # Check if SMTP is configured
    if not SMTP_HOST or not SMTP_USER or not SMTP_PASSWORD or not SMTP_FROM_EMAIL:
        return False
    
    subject = f"Welcome to TastyBite, {full_name}!"
    # The name is user input: escape it before putting it in HTML.
    safe_name = html.escape(full_name)
    
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
            }}
            .container {{
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background-color: #FF6B00;
                color: white;
                padding: 20px;
                text-align: center;
                border-radius: 8px 8px 0 0;
            }}
            .content {{
                background-color: #f8f8f8;
                padding: 30px;
                border-radius: 0 0 8px 8px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🍽️ Welcome to TastyBite!</h1>
            </div>
            <div class="content">
                <h2>Hi {safe_name},</h2>
                <p>Thank you for joining TastyBite!</p>
                <p>We're excited to have you as part of our community.</p>
                <p>Start exploring delicious meals and enjoy fast delivery right to your door.</p>
                <p>Happy ordering! 🎉</p>
                <p>Best regards,<br>The TastyBite Team</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = f"{SMTP_FROM_NAME} <{SMTP_FROM_EMAIL}>"
        msg['To'] = email
        
        part = MIMEText(html_body, 'html')
        msg.attach(part)
        
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT_SECONDS) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
        
        print(f"✅ Welcome email sent to {email}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to send welcome email: {str(e)}")
        return False
