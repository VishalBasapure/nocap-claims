# Agent instructions

Read `GEMINI.md` first. It is the full project brief: problem, decisions, architecture, IRDAI rules, edge cases, demo script and hackathon rules.

Non-negotiables:
1. The verdict comes from `app/rules/engine.py` (code), never from the LLM.
2. No mocked model responses in the app. Stubs only in `tests/`.
3. No `temperature`/`top_p`/`top_k`, no thinking level `minimal` on Gemini 4 Neon/Hydrogen. Model IDs from `app/config.py`.
4. Never invent IRDAI rules, policy UINs or clauses. New rules go in `app/rules/irdai_rules.py` with a source URL.
5. The human approves every letter. Nothing is sent automatically.
6. Run `pytest -q` before committing or deploying.
