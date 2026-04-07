from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List
from database import get_db
from schemas import schemas
from auth import get_current_user
from bson import ObjectId
from datetime import datetime
import re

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

@router.put("/{project_id}", response_model=schemas.ProjectOut)
async def update_project(project_id: str, project_update: schemas.ProjectCreate, db=Depends(get_db), current_user=Depends(get_current_user)):
    result = await db["projects"].update_one(
        {"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])},
        {"$set": project_update.dict()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
    
    updated_project = await db["projects"].find_one({"_id": ObjectId(project_id)})
    return updated_project

@router.delete("/{project_id}")
async def delete_project(project_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
    
    await db["projects"].delete_one({"_id": ObjectId(project_id)})
    await db["requirements"].delete_many({"project_id": project_id})
    await db["experiments"].delete_many({"project_id": project_id})
    return {"message": "Проєкт та всі пов'язані дані видалено"}

@router.post("/{project_id}/requirements", response_model=schemas.RequirementOut)
async def add_requirement_manual(project_id: str, requirement: schemas.RequirementBase, db=Depends(get_db), current_user=Depends(get_current_user)):
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
    
    new_req = requirement.dict()
    new_req["project_id"] = project_id
    result = await db["requirements"].insert_one(new_req)
    new_req["_id"] = result.inserted_id
    return new_req

@router.post("/{project_id}/upload")
async def upload_artifacts(project_id: str, file: UploadFile = File(...), db=Depends(get_db), current_user=Depends(get_current_user)):
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
    
    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = content.decode("cp1251")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Неможливо прочитати файл. Використовуйте кодування UTF-8 або CP1251")
    
    lines = text.split("\n")
    reqs = []
    req_count = await db["requirements"].count_documents({"project_id": project_id})
    
    # Improved regex: [Letters]-[Numbers] OR just numbers at start
    id_pattern = re.compile(r'^([A-Z\u0400-\u04FF]+-\d+|\d+)\s*[:.]?\s*(.*)$', re.IGNORECASE)
    
    current_id = ""
    current_text = ""
    
    def get_req_batch():
        nonlocal req_count, current_id, current_text
        if current_text.strip():
            req_count += 1
            cid = current_id if current_id else f"REQ-{req_count:03d}"
            return {
                "custom_id": cid,
                "text": current_text.strip(),
                "project_id": project_id,
                "file_name": file.filename
            }
        return None

    for line in lines:
        line = line.strip()
        if not line:
            r = get_req_batch()
            if r: reqs.append(r)
            current_id = ""; current_text = ""
            continue
            
        match = id_pattern.match(line)
        if match:
            r = get_req_batch()
            if r: reqs.append(r)
            current_id = match.group(1).upper()
            current_text = match.group(2)
        else:
            if not current_text:
                current_text = line
            else:
                current_text += " " + line
                
    r = get_req_batch()
    if r: reqs.append(r)
        
    if reqs:
        await db["requirements"].insert_many(reqs)
    
    return {"message": f"Успішно завантажено {len(reqs)} вимог"}

@router.get("/{project_id}/requirements", response_model=List[schemas.RequirementOut])
async def get_requirements(project_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    reqs = await db["requirements"].find({"project_id": project_id}).to_list(length=1000)
    return reqs

@router.put("/{project_id}/requirements/{req_id}", response_model=schemas.RequirementOut)
async def update_requirement(project_id: str, req_id: str, req_update: schemas.RequirementBase, db=Depends(get_db), current_user=Depends(get_current_user)):
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
        
    result = await db["requirements"].update_one(
        {"_id": ObjectId(req_id), "project_id": project_id},
        {"$set": {"text": req_update.text, "custom_id": req_update.custom_id}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Вимогу не знайдено")
        
    updated_req = await db["requirements"].find_one({"_id": ObjectId(req_id)})
    return updated_req

@router.delete("/{project_id}/requirements")
async def delete_all_requirements(project_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project ownership
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
        
    # Get all requirement IDs for this project to delete associated links
    reqs = await db["requirements"].find({"project_id": project_id}).to_list(length=None)
    req_ids = [str(r["_id"]) for r in reqs]
    
    # Delete all requirements
    await db["requirements"].delete_many({"project_id": project_id})
    
    # Delete all links associated with these requirements
    if req_ids:
        await db["links"].delete_many({"$or": [{"source_id": {"$in": req_ids}}, {"target_id": {"$in": req_ids}}]})
        
    return {"message": "Усі вимоги та їх зв'язки видалено"}

@router.delete("/{project_id}/requirements/batch")
async def delete_requirements_batch(project_id: str, req_ids: List[str], db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project ownership
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
        
    # Convert string IDs to ObjectIds
    obj_ids = [ObjectId(rid) for rid in req_ids]
    
    # Delete selected requirements
    result = await db["requirements"].delete_many({"_id": {"$in": obj_ids}, "project_id": project_id})
    
    # Delete all links associated with these requirements
    await db["links"].delete_many({"$or": [{"source_id": {"$in": req_ids}}, {"target_id": {"$in": req_ids}}]})
        
    return {"message": f"Видалено {result.deleted_count} вимог та їх зв'язки"}

@router.delete("/{project_id}/requirements/{req_id}")
async def delete_requirement(project_id: str, req_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Проєкт не знайдено")
        
    result = await db["requirements"].delete_one({"_id": ObjectId(req_id), "project_id": project_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Вимогу не знайдено")
        
    await db["links"].delete_many({"$or": [{"source_id": req_id}, {"target_id": req_id}]})
    return {"message": "Вимогу та її зв'язки видалено"}
