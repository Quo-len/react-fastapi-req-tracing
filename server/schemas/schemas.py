from pydantic import BaseModel, Field, ConfigDict, BeforeValidator
from typing import List, Optional, Annotated
from datetime import datetime

# Custom type to handle MongoDB ObjectId conversion to string
PyObjectId = Annotated[str, BeforeValidator(str)]

class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=72)

class UserOut(UserBase):
    id: PyObjectId = Field(alias="_id")
    is_active: bool

    model_config = ConfigDict(populate_by_name=True)

class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None

class ProjectCreate(ProjectBase):
    pass

class ProjectOut(ProjectBase):
    id: PyObjectId = Field(alias="_id")
    owner_id: str
    created_at: datetime

    model_config = ConfigDict(populate_by_name=True)

class RequirementBase(BaseModel):
    custom_id: str
    text: str
    file_name: str

class RequirementCreate(RequirementBase):
    project_id: str

class RequirementOut(RequirementBase):
    id: PyObjectId = Field(alias="_id")
    project_id: str

    model_config = ConfigDict(populate_by_name=True)

class LinkBase(BaseModel):
    source_id: str
    target_id: str
    similarity_score: float
    method: str
    is_manual: bool = False
    is_applied: bool = False
    experiment_id: Optional[str] = None

class LinkCreate(LinkBase):
    pass

class LinkOut(LinkBase):
    id: PyObjectId = Field(alias="_id")

    model_config = ConfigDict(populate_by_name=True)

class ExperimentBase(BaseModel):
    method: str
    threshold: float

class ExperimentCreate(ExperimentBase):
    project_id: str
    execution_time: float

class ExperimentOut(ExperimentBase):
    id: PyObjectId = Field(alias="_id")
    project_id: str
    execution_time: float
    created_at: datetime
    link_count: int = 0
    links: Optional[List[LinkOut]] = None # Added links

    model_config = ConfigDict(populate_by_name=True)

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
