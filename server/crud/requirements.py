from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import delete, or_
from models.models import Requirement, Link
from typing import List

async def get_requirements(db: AsyncSession, project_id: str) -> List[Requirement]:
    result = await db.execute(select(Requirement).where(Requirement.project_id == project_id))
    return list(result.scalars().all())

async def create_requirement(db: AsyncSession, project_id: str, custom_id: str, text: str, file_name: str) -> Requirement:
    req = Requirement(project_id=project_id, custom_id=custom_id, text=text, file_name=file_name)
    db.add(req)
    await db.commit()
    await db.refresh(req)
    return req

async def delete_all_requirements(db: AsyncSession, project_id: str):
    reqs = await get_requirements(db, project_id)
    req_ids = [r.id for r in reqs]
    
    await db.execute(delete(Requirement).where(Requirement.project_id == project_id))
    if req_ids:
        await db.execute(delete(Link).where(or_(Link.source_id.in_(req_ids), Link.target_id.in_(req_ids))))
    await db.commit()
