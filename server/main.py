from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import auth, projects, tracing, export
from database import engine, Base
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI(title="Requirements Traceability Tool")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tracing.router)
app.include_router(export.router)

@app.get("/")
async def root():
    return {"message": "Welcome to the Requirements Traceability API"}
