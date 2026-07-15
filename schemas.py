from pydantic import BaseModel
from typing import List

class StudentBase(BaseModel):
    id: int
    full_name: str
    email: str

    class Config:
        orm_mode = True # For SQLAlchemy ORM models

class CourseStudentsResponse(BaseModel):
    course_id: int
    course_name: str
    total_students: int
    students: List[StudentBase]
