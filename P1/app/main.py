# main.py - entry point of the "JPEG as a Service" API.
#
# FastAPI reads the Python type hints and decorators below to build the
# HTTP routes, validate inputs, and generate the interactive docs at /docs.

from fastapi import FastAPI

# The application object. Uvicorn (the web server that `fastapi run` starts)
# looks for this variable to know what to serve. The title shows up in /docs.
app = FastAPI(title="JPEG as a Service")


# @app.get("/health") registers the function below as the handler for
# HTTP GET requests to the path /health.
@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check: if this answers, the server is up."""
    # FastAPI converts the returned dict to JSON automatically,
    # so the client receives: {"status": "ok"} with HTTP 200.
    return {"status": "ok"}
