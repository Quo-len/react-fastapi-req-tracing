from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from models.models import User
from auth import get_current_user
from crud import projects as projects_crud
from crud import requirements as requirements_crud
from crud import links as links_crud
import io
import csv

router = APIRouter(prefix="/export", tags=["export"])

@router.get("/{project_id}/csv")
async def export_csv(project_id: str, experiment_id: str = None, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = await projects_crud.get_project(db, project_id, current_user.id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    reqs = await requirements_crud.get_requirements(db, project_id)
    req_map = {r.id: r.custom_id for r in reqs}
    
    links = await links_crud.get_links(db, project_id, experiment_id)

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
