from fastapi import FastAPI

from rca_routes import router  # your new RCA-only routes

import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)

app = FastAPI(title="AI RCA Engine", version="1.0")


app.include_router(router)

@app.get("/")
def root():
    return {"message": "AI RCA Engine is running"}