import os

import uvicorn
from fastapi import FastAPI

from .routes import health

app = FastAPI()
app.include_router(health.router, prefix="/api")


def main() -> None:
    port = int(os.getenv("BACKEND_PORT"))
    uvicorn.run(app, host="0.0.0.0", port=port)
