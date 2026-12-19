from fastapi import FastAPI
import uvicorn

import os

app = FastAPI()

#def main() -> None:
#    print("Hello from otp-hackathon!")

@app.get("/api/")
def read_root():
    return {"talan": "mukodo"}

def main() -> None:
    port = int(os.getenv("BACKEND_PORT"))
    uvicorn.run(app, host="0.0.0.0", port=port)
