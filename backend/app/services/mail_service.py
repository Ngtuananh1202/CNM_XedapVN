import smtplib
from email.message import EmailMessage
from urllib.parse import quote

from app.core.config import settings


def send_verification_email(recipient_email: str, recipient_name: str, verification_token: str) -> None:
    base_url = settings.FRONTEND_URL.rstrip("/")
    verification_url = f"{base_url}/?verify_token={quote(verification_token, safe='')}"

    message = EmailMessage()
    message["Subject"] = "Xác thực địa chỉ email VeloYellow"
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
        <p><a href="{verification_url}" target="_blank" rel="noopener noreferrer">Xác thực tài khoản VeloYellow</a></p>
        <p>Hoặc copy liên kết: <code>{verification_url}</code></p>
        <p>Nếu bạn không yêu cầu đăng ký tài khoản, hãy bỏ qua email này.</p>
        """,
        subtype="html",
    )

    with smtplib.SMTP(settings.MAILTRAP_HOST, settings.MAILTRAP_PORT, timeout=15) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        if settings.MAILTRAP_USER:
            smtp.login(settings.MAILTRAP_USER, settings.MAILTRAP_PASSWORD)
        smtp.send_message(message)