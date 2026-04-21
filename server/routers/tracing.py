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
    
    db_links = []
    for link in links_data:
        new_link = {
            "source_id": str(link["source_id"]),
            "target_id": str(link["target_id"]),
            "similarity_score": float(link["similarity_score"]),
            "method": str(link["method"]),
            "experiment_id": str(experiment["_id"]),
            "project_id": project_id,
            "is_manual": False
        }
        db_links.append(new_link)
        
    if db_links:
        result = await db["links"].insert_many(db_links)
        # Add generated IDs back to the links for the response
        for i, link in enumerate(db_links):
            link["_id"] = result.inserted_ids[i]
            
    experiment["links"] = db_links
    return experiment

@router.get("/{project_id}/links", response_model=List[schemas.LinkOut])
async def get_links(project_id: str, experiment_id: str = None, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    query = {"project_id": project_id}
    if experiment_id:
        query["experiment_id"] = experiment_id
    else:
        # BY DEFAULT: Only return links that belong to the active project (None)
        query["experiment_id"] = None
    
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
    new_link["project_id"] = project_id # Added project_id
    new_link["is_manual"] = True
    new_link["method"] = "Manual"
    
    result = await db["links"].insert_one(new_link)
    new_link["_id"] = result.inserted_id
    return new_link

@router.delete("/{project_id}/links/all")
async def delete_all_links(project_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Delete ONLY base links (manual or applied), PRESERVE experiment history
    result = await db["links"].delete_many({
        "project_id": project_id,
        "experiment_id": None
    })
    return {"message": f"Project links cleared ({result.deleted_count}). Experiment history preserved."}

@router.delete("/{project_id}/links/between")
async def delete_links_between(project_id: str, source_id: str, target_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Only delete from the current project view (base links)
    result = await db["links"].delete_many({
        "project_id": project_id,
        "experiment_id": None,
        "$or": [
            {"source_id": source_id, "target_id": target_id},
            {"source_id": target_id, "target_id": source_id}
        ]
    })
    return {"message": f"Deleted {result.deleted_count} links from project view"}

@router.delete("/{project_id}/links/{link_id}")
async def delete_link(project_id: str, link_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Only delete base/manual links, don't touch experiment history
    result = await db["links"].delete_one({
        "_id": ObjectId(link_id), 
        "project_id": project_id,
        "experiment_id": None # Only delete from current project view
    })
    
    if result.deleted_count == 0:
        # If not found in base, it might be a direct experiment link delete
        result = await db["links"].delete_one({"_id": ObjectId(link_id), "project_id": project_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Link not found")
            
    return {"message": "Link deleted"}

@router.post("/{project_id}/links/{link_id}/accept", response_model=schemas.LinkOut)
async def accept_link(project_id: str, link_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Find the source link (usually from an experiment)
    source_link = await db["links"].find_one({"_id": ObjectId(link_id), "project_id": project_id})
    if not source_link:
        raise HTTPException(status_code=404, detail="Link not found")
        
    # Check if a link already exists in the base state between these two
    existing = await db["links"].find_one({
        "project_id": project_id,
        "experiment_id": None,
        "source_id": source_link["source_id"],
        "target_id": source_link["target_id"]
    })
    
    if existing:
        # If it already exists, just return it (it's already "accepted" or manual)
        existing["_id"] = str(existing["_id"])
        return existing

    # Create a new "applied" link in the base state
    new_link = {
        "source_id": source_link["source_id"],
        "target_id": source_link["target_id"],
        "similarity_score": source_link["similarity_score"],
        "method": source_link["method"],
        "project_id": project_id,
        "experiment_id": None,
        "is_manual": False,
        "is_applied": True
    }
    
    result = await db["links"].insert_one(new_link)
    new_link["_id"] = result.inserted_id
    return new_link

@router.post("/{project_id}/experiments/{experiment_id}/apply")
async def apply_experiment(project_id: str, experiment_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # 1. Delete CURRENT applied links, but PRESERVE MANUAL links
    await db["links"].delete_many({
        "project_id": project_id,
        "experiment_id": None,
        "is_manual": False # Only delete non-manual base links
    })
    
    # 2. Find links from the experiment to CLONE them into the base state
    exp_links = await db["links"].find({"experiment_id": experiment_id, "project_id": project_id}).to_list(length=5000)
    
    if exp_links:
        cloned_links = []
        for link in exp_links:
            # Check if a manual link already exists between these two to avoid duplicates
            existing = await db["links"].find_one({
                "project_id": project_id,
                "experiment_id": None,
                "source_id": link["source_id"],
                "target_id": link["target_id"]
            })
            if existing: continue

            new_link = {
                "source_id": link["source_id"],
                "target_id": link["target_id"],
                "similarity_score": link["similarity_score"],
                "method": link["method"],
                "project_id": project_id,
                "experiment_id": None, # Null marks it as part of the "Active Project"
                "is_manual": False,
                "is_applied": True
            }
            cloned_links.append(new_link)
        
        if cloned_links:
            await db["links"].insert_many(cloned_links)
    
    return {"message": f"Applied experiment. {len(cloned_links)} links cloned to project view. Manual links and original history preserved."}

@router.delete("/{project_id}/experiments/all")
async def delete_all_experiments(project_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    # Delete all experiments for this project
    await db["experiments"].delete_many({"project_id": project_id})
    # Delete all links associated with ANY experiment in this project (experiment_id is not None)
    await db["links"].delete_many({"project_id": project_id, "experiment_id": {"$ne": None}})
    
    return {"message": "All experiments and their historical links deleted"}

@router.delete("/{project_id}/experiments/batch")
async def delete_experiments_batch(project_id: str, experiment_ids: List[str], db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
        
    obj_ids = [ObjectId(eid) for eid in experiment_ids]
    
    # Delete experiments
    await db["experiments"].delete_many({"_id": {"$in": obj_ids}, "project_id": project_id})
    # Delete associated links
    await db["links"].delete_many({"experiment_id": {"$in": experiment_ids}, "project_id": project_id})
    
    return {"message": "Selected experiments and their links deleted"}

@router.get("/{project_id}/experiments", response_model=List[schemas.ExperimentOut])
async def get_experiments(project_id: str, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    exps = await db["experiments"].find({"project_id": project_id}).to_list(length=100)
    
    # Populate link counts for each experiment
    for exp in exps:
        count = await db["links"].count_documents({"experiment_id": str(exp["_id"])})
        exp["link_count"] = count
        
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
