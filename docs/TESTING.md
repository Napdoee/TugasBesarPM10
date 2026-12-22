# Testing and definition of done

## Backend (A)
- `python -m pytest -q` passes.
- On port 8010: /health 200; valid loan 201; nim "123" 422; too many items 409;
  unknown tool 404; /api/logs/summary 200.
- `.env` is ignored by Git; `SECRET_TOKEN` is read with python-dotenv and never printed.

## Frontend and Java (B)
- `python -m pytest -q tests/test_rendering.py` passes.
- On port 8011 every page returns 200.
- `javac` compiles `java-module/src` and `java -cp java-module/out Main` demonstrates
  SRP, OCP, LSP, ISP, DIP, polymorphism and constructor injection.
- The app runs locally with uvicorn and local SQLite; Docker is not required.

## Integration check (both, after merging backend then frontend/Java)
1. `python -m pytest -q`
2. `uvicorn backend.main:app --port 8000`
3. In the browser: create a tool, submit a loan, approve, return; stock is restored.
4. Submit a loan with a bad NIM: an Indonesian error appears.
5. "Evaluasi AI" shows grade, score and source.
6. Two tabs on /monitoring: online 2, tick every 5 s; restart the server and both reconnect.
7. Record Lighthouse results (Fast 3G, `/csr` vs `/ssr`, FCP and LCP table) in README.
8. `git status` is clean; no .env or *.db tracked. Tag `v1.0.0`.

## Screenshots for the report
Dashboard, catalog, form validation error, AI result, monitoring with 2 clients,
log summary, Lighthouse CSR vs SSR, Java SOLID output, Swagger /docs, git graph.
