from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, or_
from database import get_db
from models.models import Project, Requirement, Link, User
from auth import get_current_user
import io
import csv

router = APIRouter(prefix="/export", tags=["export"])

@router.get("/{project_id}/csv")
async def export_csv(project_id: str, experiment_id: str = None, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = await db.execute(select(Project).where(and_(Project.id == project_id, Project.owner_id == current_user.id)))
    project = result.scalars().first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    req_result = await db.execute(select(Requirement).where(Requirement.project_id == project_id))
    reqs = req_result.scalars().all()
    req_map = {r.id: r.custom_id for r in reqs}
    req_ids = list(req_map.keys())
    
    if experiment_id:
        link_result = await db.execute(select(Link).where(and_(Link.source_id.in_(req_ids), Link.experiment_id == experiment_id)))
    else:
        link_result = await db.execute(select(Link).where(Link.source_id.in_(req_ids)))
        
    links = link_result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Source ID", "Target ID", "Similarity Score", "Method", "Is Manual"])

    for link in links:
        source_id = req_map.get(link.source_id, link.source_id)
        target_id = req_map.get(link.target_id, link.target_id)
        writer.writerow([
            source_id,
            target_id,
            link.similarity_score,
            link.method,
            link.is_manual
        ])

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=traceability_{project_id}.csv"}
    )
