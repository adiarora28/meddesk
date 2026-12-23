#!/usr/bin/env bash
# Creates labels, a milestone per day and one issue per task of the 7-day plan.
# Needs the GitHub CLI, signed in:  gh auth login
# Run once from the repository folder:  bash scripts/create_issues.sh
# Fill in your teammates' GitHub usernames first.
set -euo pipefail

AKHIL="${AKHIL:-}"      # e.g. export AKHIL=akhil-github-name
ADITYA="${ADITYA:-adiarora28}"
SHIVAM="${SHIVAM:-}"

for l in "core:2F6DB5" "additional:8A6FB5" "shared:6B7280" "docs:D9772B" "testing:14213D" "backlog:BBBBBB"; do
  gh label create "${l%%:*}" --color "${l##*:}" --force >/dev/null
done

for d in 1 2 3 4 5 6 7; do
  gh api "repos/{owner}/{repo}/milestones" -f title="Day $d" >/dev/null 2>&1 || true
done

issue() { # title, label, day, owner, body
  local args=(--title "$1" --label "$2" --milestone "Day $3" --body "$5")
  [ -n "$4" ] && args+=(--assignee "$4")
  gh issue create "${args[@]}" >/dev/null && echo "created: $1"
}

issue "Choose the hosted model provider (must return token log-probabilities)" shared 1 "$AKHIL" "Test two providers with HostedClient. Record speed, free-tier limits and whether logprobs come back. Done when: LLM_* secrets set and one real answer drafted."
issue "Deploy hello world on Streamlit Community Cloud + Supabase database" shared 1 "$ADITYA" "Done when: the live URL shows the three pages and writes to Postgres."
issue "Agree the shared schema and demo data" shared 1 "$SHIVAM" "Review schema.py together. Load data/demo_questions.csv with scripts/seed_demo.py. Done when: merged with all three approvals."

issue "Core 1 · Answer engine: prompt, certainty score, timeouts" core 2 "$AKHIL" "engine.py + llm.py. Done when: tests cover the score and the failure path; drafts saved."
issue "Core 2 · Topic guard: classifier and routing rules" core 2 "$ADITYA" "guard.py. Replace the TF-IDF similarity with the Task 2 domain classifier if it helps. Done when: routing tests cover all five reasons."
issue "Core 3 · Review queue: ordering and accept / edit / reject" core 2 "$SHIVAM" "review.py + pages/2_Queue.py. Done when: decisions saved with the draft_correct label."

issue "Nurse view: my questions, status and replies" core 3 "$AKHIL" "pages/1_Ask.py. Done when: a nurse sees the pharmacist's reply without refreshing by hand."
issue "Routing writes to the database and reads the active cut-off" core 3 "$ADITYA" "workflow.py + guard.py. Done when: end-to-end test passes on Postgres too."
issue "Decisions update status and reply" core 3 "$SHIVAM" "Done when: the full loop works on the live URL."

issue "A1 · Reuse of verified answers" additional 4 "$AKHIL" "reuse.py. Consider sentence embeddings; check app memory on Streamlit Cloud. Done when: a repeat question is answered from Claire's saved answer."
issue "A2 · New-topic alert" additional 4 "$ADITYA" "alerts.py + pages/3_Insights.py. Done when: three questions on a new drug raise one alert with examples."
issue "A3 · Shadow mode and COIN cut-off proposal" additional 4 "$SHIVAM" "calibration.py + pages/3_Insights.py. Seed pairs from our labelled cache. Done when: a proposal can be approved and routing uses it."

issue "Connect A1 before the model call; B3 'Ask Claire to check' if ahead" additional 5 "$AKHIL" "Feature freeze at the end of day 5."
issue "Show alerts with links to the queue" additional 5 "$ADITYA" "Feature freeze at the end of day 5."
issue "Cut-off history and approval flow" additional 5 "$SHIVAM" "Feature freeze at the end of day 5."

issue "Test the provider-down path and the nurse view" testing 6 "$AKHIL" ""
issue "End-to-end test script, empty states and error messages" testing 6 "$ADITYA" ""
issue "Edge cases for the queue and A3; realistic demo data" testing 6 "$SHIVAM" ""

issue "README: purpose, live URL, set-up, architecture, tests" docs 7 "$AKHIL" ""
issue "Pitch deck: Claire's problem, demo, value" docs 7 "$ADITYA" ""
issue "Demo script, backup video and GenAI usage log" docs 7 "$SHIVAM" ""
