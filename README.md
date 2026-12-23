# MedDesk

MedDesk answers hospital nurses' and doctors' routine medicine questions straight away, and sends everything it is unsure about, or that looks new, to the Medicines Information pharmacist. The pharmacist's answers are saved, reused for repeat questions, and used to recalibrate when MedDesk may answer on its own.

DSA 1 · EPITA Action Learning · Sai Akhil Singade, Aditya Arora, Shivam Vivek Rai

**Live app:** _add the Streamlit Cloud URL here_

## How it works

1. A nurse asks a question and says how urgent it is.
2. If the pharmacist already answered the same question, MedDesk reuses her answer (A1).
3. Otherwise the language model drafts an answer, and MedDesk scores how unsure it is.
4. The topic guard sends the question to the pharmacist if the model failed, if MedDesk is still in its learning phase, if the topic looks new, or if the model is not sure enough. Otherwise the nurse gets the answer at once, marked as AI.
5. The pharmacist works through her queue, urgent first, and accepts, edits or rejects each draft. The nurse sees the reply.
6. Her decisions set the cut-off for automatic answers (A3, COIN), and questions on a growing new topic raise an alert (A2).

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
python scripts/seed_demo.py        # optional: demo questions and past decisions
streamlit run app.py
```

Sign in as a nurse with any name, or as the pharmacist with `PHARMACIST_PASSWORD` from your secrets file. With `LLM_PROVIDER = "mock"` no key or network is needed: questions containing "unsure" get a high uncertainty and questions containing "fail" simulate a model failure.

## Tests

```bash
pytest -q        # unit tests and an end-to-end test on SQLite with the mock model
ruff check .     # style
```

CI runs both on every push and pull request.

## Project layout

| Path | What | Owner |
| --- | --- | --- |
| `app.py`, `meddesk/ui.py` | Sign-in and shared page helpers | Shared |
| `meddesk/schema.py` | Shared record: the team's contract | Shared |
| `meddesk/db.py` | Database tables and all reads and writes | Shared |
| `meddesk/llm.py` | Hosted and mock model clients | Akhil |
| `meddesk/engine.py`, `pages/1_Ask.py` | Core 1 · Answer engine, nurse view | Akhil |
| `meddesk/reuse.py` | A1 · Reuse of verified answers | Akhil |
| `meddesk/guard.py`, `meddesk/workflow.py` | Core 2 · Topic guard and routing | Aditya |
| `meddesk/alerts.py` | A2 · New-topic alert | Aditya |
| `meddesk/review.py`, `pages/2_Queue.py` | Core 3 · Review queue | Shivam |
| `meddesk/calibration.py`, `pages/3_Insights.py` | A3 · Recalibration with a safe start | Shivam |

## Deploy

1. Create a free Supabase project and copy its Postgres connection string.
2. On Streamlit Community Cloud, create an app from this repository with `app.py` as the entry point.
3. Paste the contents of `secrets.toml` (with the Supabase `DATABASE_URL`) in the app's Secrets.

## Safety note

MedDesk is a student project, not a medical device. Demo answers are placeholders, not pharmacist-checked advice.
