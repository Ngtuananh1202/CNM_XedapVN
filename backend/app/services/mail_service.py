import smtplib
from email.message import EmailMessage
from urllib.parse import quote

from app.core.config import settings


def send_verification_email(
    recipient_email: str, recipient_name: str, verification_token: str
) -> None:
    base_url = settings.FRONTEND_URL.rstrip("/")
    verification_url = f"{base_url}/?verify_token={quote(verification_token, safe='')}"

    message = EmailMessage()
    message["Subject"] = "Xác thực địa chỉ email XedapVN"
    message["From"] = f"{settings.MAILTRAP_FROM_NAME} <{settings.MAILTRAP_FROM_EMAIL}>"
    message["To"] = recipient_email
    message.set_content(
        f"Xin chào {recipient_name},\n\n"
        "Nhấn vào liên kết sau để xác nhận và hoàn tất tạo tài khoản trong 15 phút:\n"
        f"{verification_url}\n\n"
        "Nếu bạn không yêu cầu đăng ký tài khoản, hãy bỏ qua email này.\n"
    )
    message.add_alternative(
        f"""\
        <p>Xin chào {recipient_name},</p>
        <p>Nhấn vào liên kết sau để xác nhận và hoàn tất tạo tài khoản trong 15 phút:</p>
        <p><a href="{verification_url}" target="_blank" rel="noopener noreferrer">Xác thực tài khoản XedapVN</a></p>
        <p>Hoặc copy liên kết: <code>{verification_url}</code></p>
        <p>Nếu bạn không yêu cầu đăng ký tài khoản, hãy bỏ qua email này.</p>
        """,
        subtype="html",
    )

    with smtplib.SMTP(
        settings.MAILTRAP_HOST, settings.MAILTRAP_PORT, timeout=15
    ) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        if settings.MAILTRAP_USER:
            smtp.login(settings.MAILTRAP_USER, settings.MAILTRAP_PASSWORD)
        smtp.send_message(message)


def send_password_reset_otp(
    recipient_email: str, recipient_name: str, otp: str
) -> None:
    message = EmailMessage()
    message["Subject"] = "Mã OTP đặt lại mật khẩu XedapVN"
    message["From"] = f"{settings.MAILTRAP_FROM_NAME} <{settings.MAILTRAP_FROM_EMAIL}>"
    message["To"] = recipient_email
    message.set_content(
        f"Xin chào {recipient_name},\n\n"
        f"Mã OTP đặt lại mật khẩu của bạn là: {otp}\n"
        "Mã có hiệu lực trong 10 phút.\n\n"
        "Nếu bạn không yêu cầu đặt lại mật khẩu, hãy bỏ qua email này.\n"
    )
    message.add_alternative(
        f"""\
        <p>Xin chào {recipient_name},</p>
        <p>Mã OTP đặt lại mật khẩu của bạn:</p>
        <p style="font-size:28px;font-weight:bold;letter-spacing:8px">{otp}</p>
        <p>Mã có hiệu lực trong 10 phút.</p>
        <p>Nếu bạn không yêu cầu đặt lại mật khẩu, hãy bỏ qua email này.</p>
        """,
        subtype="html",
    )

    with smtplib.SMTP(
        settings.MAILTRAP_HOST, settings.MAILTRAP_PORT, timeout=15
    ) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        if settings.MAILTRAP_USER:
            smtp.login(settings.MAILTRAP_USER, settings.MAILTRAP_PASSWORD)
        smtp.send_message(message)
