from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.call_routes import router as call_router
import uvicorn

app = FastAPI(
    title="AI Calling Agent",
    description="Intelligent conversational AI calling agent with RAG capabilities",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(call_router)


@app.get("/")
async def root():
    return {
        "message": "AI Calling Agent API",
        "version": "1.0.0",
        "endpoints": {
            "make_call": "/api/make-call",
            "add_knowledge": "/api/knowledge-base/add",
            "health": "/api/health",
            "docs": "/docs"
        }
    }


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)