from fastapi import APIRouter, Depends, HTTPException
from typing import List
from database import get_db
from schemas import schemas
from auth import get_current_user
from logic import tracing
from bson import ObjectId
from models.models import Requirement
from datetime import datetime

router = APIRouter(prefix="/tracing", tags=["tracing"])

@router.post("/{project_id}/run", response_model=schemas.ExperimentOut)
async def run_tracing(project_id: str, method: str, threshold: float, db=Depends(get_db), current_user=Depends(get_current_user)):
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    reqs_data = await db["requirements"].find({"project_id": project_id}).to_list(length=1000)
    if len(reqs_data) < 2:
        raise HTTPException(status_code=400, detail="Not enough requirements to trace")
    
    # Convert dicts to models for the tracing logic
    reqs = [Requirement(**r) for r in reqs_data]
        
    links_data = []
    execution_time = 0
    
    if method == "Lexical":
        links_data, execution_time = tracing.lexical_trace(reqs, threshold)
    elif method == "TF-IDF":
        links_data, execution_time = tracing.tfidf_trace(reqs, threshold)
    elif method == "LSA":
        links_data, execution_time = tracing.lsa_trace(reqs, threshold)
    elif method == "BERT":
        links_data, execution_time = tracing.bert_trace(reqs, threshold)
    else:
        raise HTTPException(status_code=400, detail="Invalid tracing method")
        
    experiment = {
        "project_id": project_id,
        "method": method,
        "threshold": threshold,
        "execution_time": execution_time,
        "created_at": datetime.utcnow()
    }
    exp_result = await db["experiments"].insert_one(experiment)
    experiment["_id"] = exp_result.inserted_id
    
    for link in links_data:
        link["experiment_id"] = str(experiment["_id"])
        # Ensure source_id and target_id are strings
        link["source_id"] = str(link["source_id"])
        link["target_id"] = str(link["target_id"])
        
    if links_data:
        await db["links"].insert_many(links_data)
    
    return experiment

@router.get("/{project_id}/links", response_model=List[schemas.LinkOut])
async def get_links(project_id: str, experiment_id: str = None, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    query = {}
    if experiment_id:
        query["experiment_id"] = experiment_id
    
    # We need to filter links by requirements that belong to the project
    # In MongoDB, we might want to store project_id in Link as well for easier querying
    # But for now, let's just query by experiment_id or all links for the project's reqs
    
    req_ids = [str(r["_id"]) for r in await db["requirements"].find({"project_id": project_id}).to_list(length=1000)]
    query["source_id"] = {"$in": req_ids}
    
    links = await db["links"].find(query).to_list(length=5000)
    return links

@router.post("/{project_id}/links/manual", response_model=schemas.LinkOut)
async def add_manual_link(project_id: str, link: schemas.LinkCreate, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    source = await db["requirements"].find_one({"_id": ObjectId(link.source_id), "project_id": project_id})
    target = await db["requirements"].find_one({"_id": ObjectId(link.target_id), "project_id": project_id})
    
    if not source or not target:
        raise HTTPException(status_code=404, detail="One or both requirements not found in project")
        
    new_link = link.dict()
    new_link["is_manual"] = True
    new_link["method"] = "Manual"
    
    result = await db["links"].insert_one(new_link)
    new_link["_id"] = result.inserted_id
    return new_link

@router.delete("/{project_id}/links/{link_id}")
async def delete_link(project_id: str, link_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    result = await db["links"].delete_one({"_id": ObjectId(link_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Link not found")
    return {"message": "Link deleted"}

@router.get("/{project_id}/experiments", response_model=List[schemas.ExperimentOut])
async def get_experiments(project_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    exps = await db["experiments"].find({"project_id": project_id}).to_list(length=100)
    return exps

@router.delete("/{project_id}/experiments/{experiment_id}")
async def delete_experiment(project_id: str, experiment_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Delete experiment
    result = await db["experiments"].delete_one({"_id": ObjectId(experiment_id), "project_id": project_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Experiment not found")
        
    # Delete associated links
    await db["links"].delete_many({"experiment_id": experiment_id})
    
    return {"message": "Експеримент та пов'язані зв'язки видалено"}
