from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from database import get_db
from auth import get_current_user
from bson import ObjectId
import io
import csv

router = APIRouter(prefix="/export", tags=["export"])

@router.get("/{project_id}/csv")
async def export_csv(project_id: str, experiment_id: str = None, db=Depends(get_db), current_user=Depends(get_current_user)):
    # Verify project access
    project = await db["projects"].find_one({"_id": ObjectId(project_id), "owner_id": str(current_user["_id"])})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    query = {}
    if experiment_id:
        query["experiment_id"] = experiment_id
    
    reqs = await db["requirements"].find({"project_id": project_id}).to_list(length=1000)
    req_map = {str(r["_id"]): r["custom_id"] for r in reqs}
    req_ids = list(req_map.keys())
    
    query["source_id"] = {"$in": req_ids}
    links = await db["links"].find(query).to_list(length=5000)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Source ID", "Target ID", "Similarity Score", "Method", "Is Manual"])

    for link in links:
        source_id = req_map.get(link["source_id"], link["source_id"])
        target_id = req_map.get(link["target_id"], link["target_id"])
        writer.writerow([
            source_id,
            target_id,
            link["similarity_score"],
            link["method"],
            link["is_manual"]
        ])

    output.seek(0)
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=traceability_{project_id}.csv"}
    )
