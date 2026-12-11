import asyncio
import logging
import smtplib
import sys
from email.message import EmailMessage
from urllib.parse import quote

from app.core.config import settings

logger = logging.getLogger(__name__)

_PLACEHOLDER_USERS = {"", "your_gmail@gmail.com", "your_email@gmail.com"}


def _smtp_is_configured() -> bool:
    if "pytest" in sys.modules:
        return False
    user = (settings.SMTP_USER or "").strip()
    password = (settings.SMTP_PASSWORD or "").strip()
    if not user or user.lower() in _PLACEHOLDER_USERS or not password:
        return False
    return True


def _send_email_sync(
    to_email: str,
    subject: str,
    plain_body: str,
    html_body: str,
) -> None:
    smtp_user = (settings.SMTP_USER or "").strip()
    smtp_password = (settings.SMTP_PASSWORD or "").replace(" ", "").strip()
    from_email = (settings.SMTP_FROM_EMAIL or smtp_user).strip()
    from_name = (settings.SMTP_FROM_NAME or "SnapBooth").strip()

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{from_name} <{from_email}>"
    msg["To"] = to_email
    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")

    if settings.SMTP_PORT == 465:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)


async def send_password_reset_email(
    to_email: str,
    full_name: str,
    raw_token: str,
) -> bool:
    """Send a password reset email via configured SMTP server.

    Returns True if the email was dispatched, False if skipped or failed.
    Never raises to callers so forgot-password stays enumeration-safe.
    """
    if not _smtp_is_configured():
        logger.info("SMTP not configured; skipping password reset email for %s", to_email)
        return False

    base_url = settings.FRONTEND_URL.rstrip("/")
    reset_url = f"{base_url}/reset-password?token={quote(raw_token, safe='')}"
    expire_minutes = settings.PASSWORD_RESET_EXPIRE_MINUTES
    display_name = full_name.strip() or "bạn"

    subject = "Đặt lại mật khẩu SnapBooth"
    plain_body = (
        f"Xin chào {display_name},\n\n"
        f"Chúng tôi nhận được yêu cầu đặt lại mật khẩu cho tài khoản SnapBooth của bạn.\n"
        f"Mở liên kết dưới đây để tạo mật khẩu mới (hết hạn sau {expire_minutes} phút):\n\n"
        f"{reset_url}\n\n"
        f"Nếu bạn không yêu cầu đặt lại mật khẩu, hãy bỏ qua email này.\n"
    )
    html_body = f"""\
<!doctype html>
<html lang="vi">
  <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #fff9f5; color: #2b192e; padding: 24px;">
    <div style="max-width: 520px; margin: 0 auto; background: #ffffff; border-radius: 16px; padding: 28px; border: 1px solid #f3e4ea;">
      <h2 style="margin: 0 0 12px; color: #2b192e;">Đặt lại mật khẩu SnapBooth</h2>
      <p style="margin: 0 0 16px; line-height: 1.6;">Xin chào <strong>{display_name}</strong>,</p>
      <p style="margin: 0 0 20px; line-height: 1.6;">
        Chúng tôi nhận được yêu cầu đặt lại mật khẩu cho tài khoản của bạn.
        Nhấn vào nút bên dưới để chọn mật khẩu mới (liên kết có hiệu lực trong <strong>{expire_minutes} phút</strong>):
      </p>
      <p style="margin: 24px 0; text-align: center;">
        <a href="{reset_url}" style="display: inline-block; background: #c2185b; color: #ffffff; text-decoration: none; font-weight: 700; padding: 12px 24px; border-radius: 999px;">
          Đặt lại mật khẩu
        </a>
      </p>
      <p style="margin: 16px 0 0; font-size: 12px; color: #6b5b6e; word-break: break-all;">
        Nếu nút không bấm được, hãy sao chép đường dẫn sau vào trình duyệt:<br />
        <a href="{reset_url}" style="color: #c2185b;">{reset_url}</a>
      </p>
      <hr style="border: none; border-top: 1px solid #f3e4ea; margin: 20px 0;" />
      <p style="margin: 0; font-size: 12px; color: #6b5b6e;">
        Nếu bạn không yêu cầu thao tác này, bạn có thể bỏ qua email này một cách an toàn.
      </p>
    </div>
  </body>
</html>
"""

    try:
        await asyncio.to_thread(_send_email_sync, to_email, subject, plain_body, html_body)
        logger.info("Sent password reset email to %s", to_email)
        return True
    except Exception:
        logger.exception("Failed to send password reset email to %s", to_email)
        return False
