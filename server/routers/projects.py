from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from typing import List
from database import get_db
from schemas import schemas
from models.models import Project, Requirement, Link, Experiment, User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_, delete
from auth import get_current_user
from datetime import datetime
import re

router = APIRouter(prefix="/projects", tags=["projects"])

@router.post("/", response_model=schemas.ProjectOut)
async def create_project(project: schemas.ProjectCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    new_project = Project(
        name=project.name,
        description=project.description,
        owner_id=current_user.id,
        created_at=datetime.utcnow()
    )
    db.add(new_project)
    await db.commit()
    await db.refresh(new_project)
    return new_project

@router.get("/", response_model=List[schemas.ProjectOut])
async def get_projects(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(Project.owner_id == current_user.id))
    return result.scalars().all()

@router.get("/{project_id}", response_model=schemas.ProjectOut)
async def get_project(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

@router.put("/{project_id}", response_model=schemas.ProjectOut)
async def update_project(project_id: str, project_update: schemas.ProjectCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    project.name = project_update.name
    project.description = project_update.description
    await db.commit()
    await db.refresh(project)
    return project

@router.delete("/{project_id}")
async def delete_project(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    await db.execute(delete(Project).where(Project.id == project_id))
    await db.execute(delete(Requirement).where(Requirement.project_id == project_id))
    await db.execute(delete(Experiment).where(Experiment.project_id == project_id))
    await db.execute(delete(Link).where(Link.project_id == project_id))
    await db.commit()
    return {"message": "Project and all associated data deleted"}

@router.post("/{project_id}/requirements", response_model=schemas.RequirementOut)
async def add_requirement_manual(project_id: str, requirement: schemas.RequirementBase, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    new_req = Requirement(
        custom_id=requirement.custom_id,
        text=requirement.text,
        file_name=requirement.file_name,
        project_id=project_id
    )
    db.add(new_req)
    await db.commit()
    await db.refresh(new_req)
    return new_req

@router.post("/{project_id}/upload")
async def upload_artifacts(project_id: str, file: UploadFile = File(...), db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = content.decode("cp1251")
        except UnicodeDecodeError:
            raise HTTPException(status_code=400, detail="Cannot read file. Please use UTF-8 or CP1251 encoding")
    
    lines = text.split("\n")
    reqs = []
    
    count_res = await db.execute(select(Requirement).where(Requirement.project_id == project_id))
    req_count = len(count_res.scalars().all())
    
    id_pattern = re.compile(r'^([A-Z\u0400-\u04FF]+-\d+|\d+)\s*[:.]?\s*(.*)$', re.IGNORECASE)
    
    current_id = ""
    current_text = ""
    
    def get_req_batch():
        nonlocal req_count, current_id, current_text
        if current_text.strip():
            req_count += 1
            cid = current_id if current_id else f"REQ-{req_count:03d}"
            return Requirement(
                custom_id=cid,
                text=current_text.strip(),
                project_id=project_id,
                file_name=file.filename
            )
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
        db.add_all(reqs)
        await db.commit()
    
    return {"message": f"Successfully uploaded {len(reqs)} requirements"}

@router.get("/{project_id}/requirements", response_model=List[schemas.RequirementOut])
async def get_requirements(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Requirement).where(Requirement.project_id == project_id))
    return result.scalars().all()

@router.put("/{project_id}/requirements/{req_id}", response_model=schemas.RequirementOut)
async def update_requirement(project_id: str, req_id: str, req_update: schemas.RequirementBase, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    req_result = await db.execute(select(Requirement).where(and_(Requirement.id == req_id, Requirement.project_id == project_id)))
    req = req_result.scalars().first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
        
    req.text = req_update.text
    req.custom_id = req_update.custom_id
    await db.commit()
    await db.refresh(req)
    return req

@router.delete("/{project_id}/requirements")
async def delete_all_requirements(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    reqs_res = await db.execute(select(Requirement).where(Requirement.project_id == project_id))
    req_ids = [r.id for r in reqs_res.scalars().all()]
    
    await db.execute(delete(Requirement).where(Requirement.project_id == project_id))
    if req_ids:
        await db.execute(delete(Link).where(or_(Link.source_id.in_(req_ids), Link.target_id.in_(req_ids))))
    await db.commit()
    return {"message": "All requirements and their links deleted"}

@router.delete("/{project_id}/requirements/batch")
async def delete_requirements_batch(project_id: str, req_ids: List[str], db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    await db.execute(delete(Requirement).where(and_(Requirement.id.in_(req_ids), Requirement.project_id == project_id)))
    await db.execute(delete(Link).where(or_(Link.source_id.in_(req_ids), Link.target_id.in_(req_ids))))
    await db.commit()
    return {"message": f"Deleted {len(req_ids)} requirements and their links"}

@router.delete("/{project_id}/requirements/{req_id}")
async def delete_requirement(project_id: str, req_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    req_res = await db.execute(select(Requirement).where(and_(Requirement.id == req_id, Requirement.project_id == project_id)))
    req = req_res.scalars().first()
    if not req:
        raise HTTPException(status_code=404, detail="Requirement not found")
        
    await db.execute(delete(Requirement).where(Requirement.id == req_id))
    await db.execute(delete(Link).where(or_(Link.source_id == req_id, Link.target_id == req_id)))
    await db.commit()
    return {"message": "Requirement and its links deleted"}
