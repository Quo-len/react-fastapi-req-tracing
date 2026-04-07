from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import auth, projects, tracing, export
from dotenv import load_dotenv
import os

load_dotenv()

app = FastAPI(title="Requirements Traceability Tool")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tracing.router)
app.include_router(export.router)

@app.get("/")
async def root():
    return {"message": "Welcome to the Requirements Traceability API"}
