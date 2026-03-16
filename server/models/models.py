from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime
from bson import ObjectId

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, field_schema):
        field_schema.update(type="string")

class User(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    username: str
    hashed_password: str
    is_active: bool = True

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}

class Project(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    name: str
    description: Optional[str] = None
    owner_id: str # User ID as string
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}

class Requirement(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    custom_id: str
    text: str
    project_id: str
    file_name: str

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}

class Link(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    source_id: str # Requirement ID
    target_id: str # Requirement ID
    similarity_score: float
    method: str
    is_manual: bool = False
    experiment_id: Optional[str] = None

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}

class Experiment(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    project_id: str
    method: str
    threshold: float
    execution_time: float
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}
