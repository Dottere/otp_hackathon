from fastapi import FastAPI
import uvicorn

from .routes import health

import os

app = FastAPI()
app.include_router(health.router)

def main() -> None:
    port = int(os.getenv("BACKEND_PORT"))
    uvicorn.run(app, host="0.0.0.0", port=port)
