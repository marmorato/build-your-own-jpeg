# AI prompt log

Every prompt used with AI in this practice, per exercise.

## Exercise 1 - FastAPI `/health` + Docker

**Tool:** Claude Code (Claude Opus 5.5)

**Prompt:**
> I'm doing exercise 1 of my practice. I need to create an API with FastAPI that has a GET /health endpoint that returns {"status": "ok"}, and then run it inside a Docker container. Can you help me create the main.py, the requirements.txt and the Dockerfile? I'm using Python 3.12. Please add comments so I understand what each part does, and tell me the commands to build and run the container so I can see /docs in the browser.

**What the AI produced:**
- `app/main.py`: FastAPI app with `GET /health` returning `{"status": "ok"}`.
- `requirements.txt`: `fastapi[standard]` pinned (includes Uvicorn and the `fastapi` CLI).
- `Dockerfile`: `python:3.12-slim`, dependencies installed before the code is copied (layer cache), `CMD ["fastapi", "run", ...]` on port 8000.
- `.dockerignore` and the build/run commands.
- Follow-up prompt: *"Move it to the S1 repo: use a `practice1` branch and put the API in `app/main.py`, then rebuild to check it still works."* -> files moved into this repo, Dockerfile updated to `COPY app/` and `fastapi run app/main.py`, `.dockerignore` extended so the S1 files are not sent to the build.

**What I changed by hand:**
- Installed Docker Desktop and enabled Virtual Machine Platform / WSL so Docker could run; nothing changed in the code.

**How it was verified:**
- Tested locally with FastAPI's `TestClient`: `GET /health` -> `200 {"status": "ok"}`, `GET /docs` -> `200`.
- `docker build` + `docker run`, opened http://localhost:8000/docs served from the container, used "Try it out" on `/health` -> `200 {"status": "ok"}`.
- After the move to `app/main.py`: rebuilt the image, ran it, `GET /health` -> `200 {"status": "ok"}`, `GET /docs` -> `200`.
- Screenshot: [`screenshots/ex1.png`](screenshots/ex1.png).
