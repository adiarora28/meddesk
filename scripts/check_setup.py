"""One command to check a machine or a deployment is ready (owner: Aditya).

    python scripts/check_setup.py

Checks: settings load, the database answers and has our tables, and the model
client answers with word probabilities. Secrets are never printed.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import inspect, text  # noqa: E402

from meddesk.config import load_settings  # noqa: E402
from meddesk.db import Repository  # noqa: E402
from meddesk.llm import LLMError, get_client  # noqa: E402

TABLES = {"questions", "drafts", "decisions", "cutoffs", "alerts"}


def mask(url: str) -> str:
    if "@" in url and "://" in url:
        scheme, rest = url.split("://", 1)
        return f"{scheme}://***@{rest.split('@', 1)[1]}"
    return url


def main() -> int:
    ok = True
    s = load_settings()
    print(f"Database:  {mask(s.database_url)}")
    print(f"Model:     {s.llm_provider} {s.llm_model or ''}")
    try:
        repo = Repository(s.database_url)
        with repo.engine.connect() as c:
            c.execute(text("select 1"))
        missing = TABLES - set(inspect(repo.engine).get_table_names())
        if missing:
            raise RuntimeError(f"missing tables {sorted(missing)}")
        print(f"[ok]   database reachable, {len(repo.verified_answers())} verified answers")
    except Exception as e:  # report any driver error plainly
        ok = False
        print(f"[fail] database: {e}")
    try:
        r = get_client(s).complete("Can amoxicillin capsules be opened?")
        print(f"[ok]   model answered in {r.latency_ms} ms with {len(r.token_logprobs)} token probabilities")
    except (LLMError, ValueError) as e:
        ok = False
        print(f"[fail] model: {e}")
    print("Ready." if ok else "Not ready.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
