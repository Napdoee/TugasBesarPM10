# Testing and definition of done

## Backend (A)
- `python -m pytest -q` passes.
- On port 8010: /health 200; valid loan 201; nim "123" 422; too many items 409;
  unknown tool 404; /api/logs/summary 200.

## Frontend (B)
- `python -m pytest -q tests/test_rendering.py` passes.
- On port 8011 every page returns 200.
- Docker image builds and /health answers, or state that Docker was unavailable.

## Integration check (both, after merging backend then frontend)
1. `python -m pytest -q`
2. `uvicorn backend.main:app --port 8000`
3. In the browser: create a tool, submit a loan, approve, return; stock is restored.
4. Submit a loan with a bad NIM: an Indonesian error appears.
5. "Evaluasi AI" shows grade, score and source.
6. Two tabs on /monitoring: online 2, tick every 5 s; restart the server and both reconnect.
7. Record Lighthouse results in README.
8. `docker compose up --build`: /health 200.
9. `git status` is clean; no .env or *.db tracked. Tag `v1.0.0`.

## Screenshots for the report
Dashboard, catalog, form validation error, AI result, monitoring with 2 clients,
log summary, Lighthouse before/after, Swagger /docs, git graph.
