from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List
from database import get_db
from schemas import schemas
from auth import get_current_user
from bson import ObjectId
from datetime import datetime

router = APIRouter(prefix="/projects", tags=["projects"])

@router.post("/", response_model=schemas.ProjectOut)
async def create_project(project: schemas.ProjectCreate, db=Depends(get_db), current_user=Depends(get_current_user)):
    new_project = project.dict()
    new_project["owner_id"] = str(current_user["_id"])
    new_project["created_at"] = datetime.utcnow()
    result = await db["projects"].insert_one(new_project)
    new_project["_id"] = result.inserted_id
    return new_project

@router.get("/", response_model=List[schemas.ProjectOut])
async def get_projects(db=Depends(get_db), current_user=Depends(get_current_user)):
    projects = await db["projects"].find({"owner_id": str(current_user["_id"])}).to_list(length=100)
    return projects

@router.get("/{project_id}", response_model=schemas.ProjectOut)
async def get_project(project_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
    return project

@router.post("/{project_id}/upload")
async def upload_artifacts(project_id: str, file: UploadFile = File(...), db=Depends(get_db), current_user=Depends(get_current_user)):
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
    
    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        # Fallback for other encodings often used with Cyrillic
        try:
            text = content.decode("cp1251")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Неможливо прочитати файл. Використовуйте кодування UTF-8 або CP1251")
    
    lines = text.split("\n")
    reqs = []
    current_req_text = ""
    req_count = await db["requirements"].count_documents({"project_id": project_id})
    
    for line in lines:
        line = line.strip()
        if not line:
            if current_req_text:
                req_count += 1
                reqs.append({
                    "custom_id": f"REQ-{req_count:03d}",
                    "text": current_req_text.strip(),
                    "project_id": project_id,
                    "file_name": file.filename
                })
                current_req_text = ""
            continue
        current_req_text += " " + line
        
    if current_req_text:
        req_count += 1
        reqs.append({
            "custom_id": f"REQ-{req_count:03d}",
            "text": current_req_text.strip(),
            "project_id": project_id,
            "file_name": file.filename
        })
        
    if reqs:
        await db["requirements"].insert_many(reqs)
    
    return {"message": f"Успішно завантажено {len(reqs)} вимог"}

@router.get("/{project_id}/requirements", response_model=List[schemas.RequirementOut])
async def get_requirements(project_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    reqs = await db["requirements"].find({"project_id": project_id}).to_list(length=1000)
    return reqs
