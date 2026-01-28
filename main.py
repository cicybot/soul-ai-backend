from fastapi import FastAPI
import uvicorn
from api.chat import router as chat_router

app = FastAPI(title="Soul AI Backend", version="1.0.0")

# Include chat router
app.include_router(chat_router)


@app.get("/")
async def root():
    return {"message": "Soul AI Backend is running", "status": "healthy"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "soul-ai-backend"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8103, reload=True)
