import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, Boolean, DateTime, Text
from database import Base

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    owner_id = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Requirement(Base):
    __tablename__ = "requirements"
    
    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    custom_id = Column(String, nullable=False)
    text = Column(Text, nullable=False)
    project_id = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    
    # New fields for Master's Thesis
    category = Column(String, default="Functional") # Functional, Non-functional, etc.
    priority = Column(String, default="Medium")
    structured_data = Column(Text, nullable=True) # JSON string for AOC (Action-Object-Condition)
    parent_id = Column(String, nullable=True) # For hierarchical tracing
    version = Column(String, default="1.0.0")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Link(Base):
    __tablename__ = "links"
    
    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    source_id = Column(String, nullable=False)
    target_id = Column(String, nullable=False)
    similarity_score = Column(Float, nullable=False)
    method = Column(String, nullable=False)
    is_manual = Column(Boolean, default=False)
    is_applied = Column(Boolean, default=False)
    experiment_id = Column(String, nullable=True)
    project_id = Column(String, nullable=False)

class Experiment(Base):
    __tablename__ = "experiments"
    
    id = Column(String, primary_key=True, index=True, default=generate_uuid)
    project_id = Column(String, nullable=False)
    method = Column(String, nullable=False)
    threshold = Column(Float, nullable=False)
    execution_time = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
