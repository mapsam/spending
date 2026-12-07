
import hashlib
import hmac
import os
import re
import secrets
from pathlib import Path

from spending.models import AnonymizedTransaction, Statement


SECRET_PATH = Path("cache/secret.key")


EMAIL_PATTERN = re.compile(
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    re.IGNORECASE,
)

PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?1[\s.-]?)?"
    r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"
)

SENSITIVE_IDENTIFIER_PATTERN = re.compile(
    r"\b("
    r"ACCOUNT|ACCT|CARD|ROUTING|"
    r"CUSTOMER ID|MEMBER ID|"
    r"REFERENCE|REF|AUTHORIZATION|AUTH"
    r")\s*[:#*=-]?\s*"
    r"[A-Z0-9-]*\d[A-Z0-9-]*\b",
    re.IGNORECASE,
)

LONG_NUMBER_PATTERN = re.compile(
    r"(?<!\d)\d(?:[\s-]?\d){8,}(?!\d)"
)

MASKED_CARD_PATTERN = re.compile(
    r"(?<!\w)(?:[Xx*•●]\s*-?\s*){2,}\d{4}(?!\d)"
)


def load_secret(path: Path = SECRET_PATH) -> bytes:
    """Load or generate a persistent anonymization secret."""
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        fd = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
    except FileExistsError:
        secret = path.read_bytes()

        if len(secret) != 32:
            raise ValueError("Invalid anonymization secret")

        return secret

    secret = secrets.token_bytes(32)

    with os.fdopen(fd, "wb") as file:
        file.write(secret)

    return secret


def anonymize_card(
    last_four: str,
    institution: str | None,
    secret: bytes,
) -> str:
    """Generate a stable pseudonym for a card."""
    namespace = (institution or "unknown").strip().casefold()
    value = f"{namespace}:{last_four}"

    digest = hmac.new(
        secret,
        value.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    return f"card_{digest[:16]}"


def anonymize_text(
    value: str,
    card_last_four: str | None = None,
) -> str:
    """Redact residual sensitive information from transaction text."""
    value = EMAIL_PATTERN.sub("[EMAIL]", value)
    value = PHONE_PATTERN.sub("[PHONE]", value)

    value = MASKED_CARD_PATTERN.sub("[CARD]", value)

    value = SENSITIVE_IDENTIFIER_PATTERN.sub(
        lambda match: f"{match.group(1)} [REDACTED]",
        value,
    )

    value = LONG_NUMBER_PATTERN.sub(
        "[REDACTED]",
        value,
    )

    # Remove standalone occurrences of the known card digits.
    if card_last_four:
        value = re.sub(
            rf"(?<!\d){re.escape(card_last_four)}(?!\d)",
            "[CARD]",
            value,
        )

    value = re.sub(r"\s+", " ", value).strip()

    # Prevent spreadsheet formula injection.
    if value.startswith(("=", "+", "-", "@")):
        value = "'" + value

    return value or "Unknown"


def anonymize_statement(
    statement: Statement,
    secret: bytes,
    keep_last_four: bool = False,
) -> list[AnonymizedTransaction]:
    transactions: list[AnonymizedTransaction] = []

    for transaction in statement.transactions:
        last_four = (
            transaction.card_last_four
            or statement.card_last_four
        )

        card_id = None

        if last_four:
            if keep_last_four:
                card_id = last_four
            else:
                card_id = anonymize_card(
                    last_four=last_four,
                    institution=statement.institution,
                    secret=secret,
                )

        transactions.append(
            AnonymizedTransaction(
                date=transaction.date,
                merchant=anonymize_text(
                    transaction.merchant,
                    card_last_four=last_four,
                ),
                description=anonymize_text(
                    transaction.description,
                    card_last_four=last_four,
                ),
                amount=transaction.amount,
                card_id=card_id,
            )
        )

    return transactions