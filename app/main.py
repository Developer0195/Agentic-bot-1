from fastapi import FastAPI
from app.routes.call_routes import router

app = FastAPI(title="AI Calling Agent API")

app.include_router(router)

@app.get("/")
def home():
    return {"status": "API running"}
