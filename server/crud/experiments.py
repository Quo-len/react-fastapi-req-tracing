from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from models.models import Experiment
from typing import List

async def get_experiments(db: AsyncSession, project_id: str) -> List[Experiment]:
    result = await db.execute(select(Experiment).where(Experiment.project_id == project_id))
    return list(result.scalars().all())

async def create_experiment(db: AsyncSession, project_id: str, method: str, threshold: float, execution_time: float) -> Experiment:
    exp = Experiment(project_id=project_id, method=method, threshold=threshold, execution_time=execution_time)
    db.add(exp)
    await db.commit()
    await db.refresh(exp)
    return exp
