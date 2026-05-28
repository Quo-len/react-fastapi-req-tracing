from fastapi import APIRouter, Depends, HTTPException
from typing import List
from database import get_db
from schemas import schemas
from models.models import Project, Requirement, Link, Experiment, User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_, delete
from auth import get_current_user
from logic import tracing
from datetime import datetime

router = APIRouter(prefix="/tracing", tags=["tracing"])

@router.post("/{project_id}/run", response_model=schemas.ExperimentOut)
async def run_tracing(project_id: str, method: str, threshold: float, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    req_res = await db.execute(select(Requirement).where(Requirement.project_id == project_id))
    reqs = req_res.scalars().all()
    
    if len(reqs) < 2:
        raise HTTPException(status_code=400, detail="Not enough requirements to trace")
        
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
        
    experiment = Experiment(
        project_id=project_id,
        method=method,
        threshold=threshold,
        execution_time=execution_time,
        created_at=datetime.utcnow()
    )
    db.add(experiment)
    await db.commit()
    await db.refresh(experiment)
    
    db_links = []
    for link in links_data:
        new_link = Link(
            source_id=str(link["source_id"]),
            target_id=str(link["target_id"]),
            similarity_score=float(link["similarity_score"]),
            method=str(link["method"]),
            experiment_id=experiment.id,
            project_id=project_id,
            is_manual=False
        )
        db_links.append(new_link)
        
    if db_links:
        db.add_all(db_links)
        await db.commit()
            
    setattr(experiment, "links", db_links)
    return experiment

@router.get("/{project_id}/links", response_model=List[schemas.LinkOut])
async def get_links(project_id: str, experiment_id: str = None, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")

    conditions = [Link.project_id == project_id]
    if experiment_id:
        conditions.append(Link.experiment_id == experiment_id)
    else:
        conditions.append(Link.experiment_id == None)
    
    links_res = await db.execute(select(Link).where(and_(*conditions)))
    return links_res.scalars().all()

@router.post("/{project_id}/links/manual", response_model=schemas.LinkOut)
async def add_manual_link(project_id: str, link: schemas.LinkCreate, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")
        
    s_res = await db.execute(select(Requirement).where(and_(Requirement.id == link.source_id, Requirement.project_id == project_id)))
    t_res = await db.execute(select(Requirement).where(and_(Requirement.id == link.target_id, Requirement.project_id == project_id)))
    
    if not s_res.scalars().first() or not t_res.scalars().first():
        raise HTTPException(status_code=404, detail="One or both requirements not found in project")
        
    new_link = Link(
        source_id=link.source_id,
        target_id=link.target_id,
        similarity_score=link.similarity_score,
        method="Manual",
        project_id=project_id,
        is_manual=True,
        is_applied=True
    )
    db.add(new_link)
    await db.commit()
    await db.refresh(new_link)
    return new_link

@router.delete("/{project_id}/links/all")
async def delete_all_links(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")
        
    await db.execute(delete(Link).where(and_(Link.project_id == project_id, Link.experiment_id == None)))
    await db.commit()
    return {"message": "Project links cleared. Experiment history preserved."}

@router.delete("/{project_id}/links/between")
async def delete_links_between(project_id: str, source_id: str, target_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")
        
    condition = or_(
        and_(Link.source_id == source_id, Link.target_id == target_id),
        and_(Link.source_id == target_id, Link.target_id == source_id)
    )
    
    await db.execute(delete(Link).where(and_(Link.project_id == project_id, Link.experiment_id == None, condition)))
    await db.commit()
    return {"message": "Deleted links from project view"}

@router.delete("/{project_id}/links/{link_id}")
async def delete_link(project_id: str, link_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")
        
    res = await db.execute(delete(Link).where(and_(Link.id == link_id, Link.project_id == project_id, Link.experiment_id == None)))
    await db.commit()
    
    if res.rowcount == 0:
        res2 = await db.execute(delete(Link).where(and_(Link.id == link_id, Link.project_id == project_id)))
        await db.commit()
        if res2.rowcount == 0:
            raise HTTPException(status_code=404, detail="Link not found")
            
    return {"message": "Link deleted"}

@router.post("/{project_id}/links/{link_id}/accept", response_model=schemas.LinkOut)
async def accept_link(project_id: str, link_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")
        
    source_link_res = await db.execute(select(Link).where(and_(Link.id == link_id, Link.project_id == project_id)))
    source_link = source_link_res.scalars().first()
    
    if not source_link:
        raise HTTPException(status_code=404, detail="Link not found")
        
    existing_res = await db.execute(select(Link).where(and_(
        Link.project_id == project_id,
        Link.experiment_id == None,
        Link.source_id == source_link.source_id,
        Link.target_id == source_link.target_id
    )))
    existing = existing_res.scalars().first()
    
    if existing:
        return existing

    new_link = Link(
        source_id=source_link.source_id,
        target_id=source_link.target_id,
        similarity_score=source_link.similarity_score,
        method=source_link.method,
        project_id=project_id,
        experiment_id=None,
        is_manual=False,
        is_applied=True
    )
    db.add(new_link)
    await db.commit()
    await db.refresh(new_link)
    return new_link

@router.post("/{project_id}/experiments/{experiment_id}/apply")
async def apply_experiment(project_id: str, experiment_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")
        
    await db.execute(delete(Link).where(and_(
        Link.project_id == project_id,
        Link.experiment_id == None,
        Link.is_manual == False
    )))
    await db.commit()
    
    exp_links_res = await db.execute(select(Link).where(and_(Link.experiment_id == experiment_id, Link.project_id == project_id)))
    exp_links = exp_links_res.scalars().all()
    
    cloned_links = []
    for link in exp_links:
        existing_res = await db.execute(select(Link).where(and_(
            Link.project_id == project_id,
            Link.experiment_id == None,
            Link.source_id == link.source_id,
            Link.target_id == link.target_id
        )))
        if existing_res.scalars().first():
            continue

        new_link = Link(
            source_id=link.source_id,
            target_id=link.target_id,
            similarity_score=link.similarity_score,
            method=link.method,
            project_id=project_id,
            experiment_id=None,
            is_manual=False,
            is_applied=True
        )
        cloned_links.append(new_link)
        
    if cloned_links:
        db.add_all(cloned_links)
        await db.commit()
    
    return {"message": f"Applied experiment. {len(cloned_links)} links cloned to project view. Manual links and original history preserved."}

@router.delete("/{project_id}/experiments/all")
async def delete_all_experiments(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")
        
    await db.execute(delete(Experiment).where(Experiment.project_id == project_id))
    await db.execute(delete(Link).where(and_(Link.project_id == project_id, Link.experiment_id != None)))
    await db.commit()
    return {"message": "All experiments and their historical links deleted"}

@router.delete("/{project_id}/experiments/batch")
async def delete_experiments_batch(project_id: str, experiment_ids: List[str], db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")
        
    await db.execute(delete(Experiment).where(and_(Experiment.id.in_(experiment_ids), Experiment.project_id == project_id)))
    await db.execute(delete(Link).where(and_(Link.experiment_id.in_(experiment_ids), Link.project_id == project_id)))
    await db.commit()
    
    return {"message": "Selected experiments and their links deleted"}

@router.get("/{project_id}/experiments", response_model=List[schemas.ExperimentOut])
async def get_experiments(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")

    exps_res = await db.execute(select(Experiment).where(Experiment.project_id == project_id))
    exps = exps_res.scalars().all()
    
    for exp in exps:
        count_res = await db.execute(select(Link).where(Link.experiment_id == exp.id))
        exp.link_count = len(count_res.scalars().all())
        
    return exps

@router.delete("/{project_id}/experiments/{experiment_id}")
async def delete_experiment(project_id: str, experiment_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    if not result.scalars().first():
        raise HTTPException(status_code=404, detail="Project not found")
        
    res = await db.execute(delete(Experiment).where(and_(Experiment.id == experiment_id, Experiment.project_id == project_id)))
    if res.rowcount == 0:
        raise HTTPException(status_code=404, detail="Experiment not found")
        
    await db.execute(delete(Link).where(Link.experiment_id == experiment_id))
    await db.commit()
    
    return {"message": "Експеримент та пов'язані зв'язки видалено"}
