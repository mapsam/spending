
import argparse
import csv
import sys
from pathlib import Path

from spending.anonymize import (
    anonymize_statement,
    load_secret,
)
from spending.extract import extract_text
from spending.models import AnonymizedTransaction
from spending.parse import MODEL, parse_statement


CSV_FIELDS = list(AnonymizedTransaction.model_fields)


def find_statements(source: Path) -> list[Path]:
    if source.is_file() and source.suffix.lower() == ".pdf":
        return [source]

    if source.is_dir():
        return sorted(
            path
            for path in source.iterdir()
            if path.is_file()
            and path.suffix.lower() == ".pdf"
        )

    raise ValueError("Expected a PDF file or directory")


def convert(
    source: Path,
    secret: bytes,
    model: str,
    keep_last_four: bool = False,
) -> list[AnonymizedTransaction]:
    text = extract_text(source)

    statement = parse_statement(
        text=text,
        model=model,
    )

    return anonymize_statement(
        statement=statement,
        secret=secret,
        keep_last_four=keep_last_four,
    )


def write_csv(
    destination: Path,
    transactions: list[AnonymizedTransaction],
) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)

    with destination.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(AnonymizedTransaction.model_fields),
        )
        writer.writeheader()

        for transaction in transactions:
            writer.writerow(
                transaction.model_dump(mode="json")
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="De-identify bank statements into CSV"
    )

    parser.add_argument(
        "source",
        type=Path,
        help="PDF file or directory of PDF statements",
    )
    parser.add_argument(
        "destination",
        type=Path,
        help="Output CSV file",
    )
    parser.add_argument(
        "--model",
        default=MODEL,
        help="Local Ollama model",
    )
    parser.add_argument(
        "--keep-last-four",
        action="store_true",
        help="Preserve card digits instead of pseudonymizing",
    )
    parser.add_argument(
        "--secret-path",
        type=Path,
        default=Path("cache/secret.key"),
        help="Persistent anonymization secret",
    )

    args = parser.parse_args()

    try:
        paths = find_statements(args.source)
    except ValueError as exc:
        parser.error(str(exc))

    if not paths:
        parser.error("No PDF statements found")

    secret = (
        b""
        if args.keep_last_four
        else load_secret(args.secret_path)
    )

    transactions = []

    for i, path in enumerate(paths, start=1):
        print(
            f"[{i}/{len(paths)}] Processing statement...",
            flush=True,
        )

        try:
            rows = convert(
                source=path,
                secret=secret,
                model=args.model,
                keep_last_four=args.keep_last_four,
            )
        except Exception as exc:
            # Do not log raw model responses or validation
            # errors that may contain sensitive information.
            print(
                f"Statement {i} failed: {type(exc).__name__}",
                file=sys.stderr,
            )
            raise SystemExit(1) from None

        transactions.extend(rows)

        print(f"  Extracted {len(rows)} transactions")

    transactions.sort(key=lambda row: row.date)

    write_csv(
        destination=args.destination,
        transactions=transactions,
    )

    print()
    print(f"Processed {len(paths)} statements")
    print(f"Exported {len(transactions)} transactions")
    print(f"Saved to {args.destination}")
    print("Review the CSV for residual PII before sharing.")


if __name__ == "__main__":
    main()
