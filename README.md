# Spending

Locally extract and anonymize bank statement PDFs into CSVs for downstream financial analysis using Ollama.

## Setup

```bash
brew install ollama uv
uv sync
ollama pull qwen3:8b
```

## Usage

1. Start Ollama in a separate terminal with cloud functionality disabled:

   ```bash
   OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NO_CLOUD=1 ollama serve
   ```

2. Put PDF statements in the `statements/` directory.

3. Convert a single statement:

   ```bash
   uv run spending statements/example.pdf outputs/example.csv
   ```

   Or convert all statements into one CSV:

   ```bash
   uv run spending statements/ outputs/transactions.csv
   ```

## Options

- `--model qwen3:4b` — Use a smaller, faster model.
- `--keep-last-four` — Preserve card digits instead of pseudonymizing them.

## Output

```csv
date,merchant,description,amount,card_id
2026-11-01,Chevron,CHEVRON 0380800 SEATTLE WA,-54.32,card_a83f7b2d
```

Purchases are negative; deposits, payments received, and refunds are positive. No categorization is performed.

## Privacy

- All PDF processing and inference happen locally.
- Card identifiers are pseudonymized using `cache/secret.key`.
- Preserve the secret key to maintain consistent card IDs across months.
- Never commit statements, outputs, or the cache directory.
- Review exported CSVs for residual personal information before passing them to another LLM.