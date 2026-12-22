# Agent entry point

## STEP 0: ask who you are working with (mandatory)

Before reading further docs, planning, editing files or running commands, ask
this exact question and wait for the answer:

> Kamu orang pertama (A: backend) atau orang kedua (B: frontend, Docker, dokumentasi)?

- Ask at the start of every new session, even if the first message is a task.
- Do not guess from the branch name, git author, open files or commit history.
- If the answer is unclear, ask again.
- Never write the answer into a repository file: the other person shares this repo.

## STEP 1: read, in this order

1. `docs/PRD.md` (what to build)
2. `docs/CONTRACT.md` (law: names, endpoints, ownership, rules)
3. `docs/ERD.md` (data model)
4. Your role only: `docs/PROMPT_A.md` or `docs/PROMPT_B.md`
5. `docs/TESTING.md` (definition of done)

## STEP 2: check the skeleton

If `backend/main.py` does not exist, Phase 0 is not done.
- Person A: run `docs/PHASE0.md` first.
- Person B: stop and tell the user to pull `main` after Person A pushes Phase 0.

## Always

- Edit only files your role owns (see CONTRACT, "Ownership").
- Reply to the user in Indonesian. Code, comments, commits and docs are English.
- Never commit `.env`, `*.db`, `logs/`, `.venv/`. Never force-push.
- Report only results you actually observed. Never invent test or Lighthouse numbers.
