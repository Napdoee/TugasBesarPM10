# Phase 0: skeleton (Person A, on main, before parallel work)

1. Create the folder layout from CONTRACT with `__init__.py` in each package.
2. Add requirements.txt, .gitignore (.env, *.db, logs/, .venv/, __pycache__/), .env.example.
3. Add exceptions.py, and LabService / ILogTracker with the signatures in CONTRACT.
   List methods return sample data; others raise NotImplementedError.
4. Add dependencies.py, and main.py with /health, the /static mount and
   `include_router(router)`.
5. Add an empty `router` in backend/presentation/routes.py. B owns it from now on.
6. Verify that uvicorn starts and /health answers 200. Commit and push `main`.
