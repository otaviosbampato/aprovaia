import logging
import smtplib
import ssl
from collections import deque
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Protocol

from app.core.config import Settings

logger = logging.getLogger("aprovaia.email")


@dataclass(frozen=True)
class OutgoingEmail:
    to: str
    subject: str
    body: str


class EmailSender(Protocol):
    def send(self, message: OutgoingEmail) -> None: ...


class ConsoleEmailSender:
    """Somente desenvolvimento e testes: registra o e-mail no log e guarda os últimos enviados."""

    def __init__(self) -> None:
        self.sent: deque[OutgoingEmail] = deque(maxlen=50)

    def send(self, message: OutgoingEmail) -> None:
        self.sent.append(message)
        logger.info("E-mail para %s | %s\n%s", message.to, message.subject, message.body)


class SmtpEmailSender:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def send(self, message: OutgoingEmail) -> None:
        settings = self._settings
        mime = EmailMessage()
        mime["From"] = settings.email_from
        mime["To"] = message.to
        mime["Subject"] = message.subject
        mime.set_content(message.body)

        context = ssl.create_default_context()
        assert settings.smtp_host is not None
        if settings.smtp_port == 465:
            server: smtplib.SMTP = smtplib.SMTP_SSL(
                settings.smtp_host, settings.smtp_port, timeout=10, context=context
            )
        else:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10)
        with server:
            if settings.smtp_port != 465 and settings.smtp_starttls:
                server.starttls(context=context)
            if settings.smtp_username and settings.smtp_password:
                server.login(settings.smtp_username, settings.smtp_password.get_secret_value())
            server.send_message(mime)


def build_email_sender(settings: Settings) -> EmailSender:
    if settings.email_backend == "smtp":
        return SmtpEmailSender(settings)
    return ConsoleEmailSender()


def deliver(sender: EmailSender, message: OutgoingEmail) -> None:
    """Executa em background; nunca registra destinatário ou conteúdo em caso de falha."""
    try:
        sender.send(message)
    except Exception as exc:  # noqa: BLE001
        logger.error("Falha ao enviar e-mail transacional: %s", type(exc).__name__)


def _link(settings: Settings, path: str, token: str) -> str:
    return f"{settings.frontend_base_url.rstrip('/')}{path}?token={token}"


def verification_email(settings: Settings, to: str, name: str, token: str) -> OutgoingEmail:
    return OutgoingEmail(
        to=to,
        subject="Confirme seu e-mail - Aprova.ia",
        body=(
            f"Olá, {name}.\n\n"
            "Para confirmar seu e-mail, acesse o link abaixo (válido por 24 horas):\n"
            f"{_link(settings, '/verificar-email', token)}\n\n"
            "Se você não criou uma conta no Aprova.ia, ignore esta mensagem."
        ),
    )


def password_reset_email(settings: Settings, to: str, name: str, token: str) -> OutgoingEmail:
    return OutgoingEmail(
        to=to,
        subject="Redefinição de senha - Aprova.ia",
        body=(
            f"Olá, {name}.\n\n"
            "Recebemos um pedido para redefinir sua senha. Acesse o link abaixo "
            "(válido por 1 hora):\n"
            f"{_link(settings, '/redefinir-senha', token)}\n\n"
            "Se não foi você, ignore esta mensagem: sua senha continua a mesma."
        ),
    )


def already_registered_email(settings: Settings, to: str, name: str) -> OutgoingEmail:
    return OutgoingEmail(
        to=to,
        subject="Você já tem uma conta - Aprova.ia",
        body=(
            f"Olá, {name}.\n\n"
            "Alguém tentou criar uma conta com este e-mail, mas ele já está cadastrado.\n"
            f"Para entrar: {settings.frontend_base_url.rstrip('/')}/login\n"
            "Se esqueceu a senha, use a opção 'Esqueci minha senha' na tela de login.\n\n"
            "Se não foi você, ignore esta mensagem."
        ),
    )
