# Tools

Python scripts for deterministic execution. Each script does one thing reliably.

## Conventions
- Load credentials from `.env` using `python-dotenv`
- Accept inputs via CLI args or stdin
- Write outputs to `.tmp/` or cloud services
- Exit with non-zero code on failure
