import uvicorn
from fastapi import FastAPI

from otp_hackathon.core.config import settings
from otp_hackathon.routes import health

app = FastAPI()
app.include_router(health.router, prefix="/api")


def main() -> None:
    uvicorn.run(app, host="0.0.0.0", port=settings.backend_port)
