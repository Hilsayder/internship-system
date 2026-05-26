from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: str


class UserCreate(UserBase):
    password: str
    group: Optional[str] = None
    department: Optional[str] = None


class UserResponse(UserBase):
    id: int
    is_active: bool
    group: Optional[str] = None
    department: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class InternshipBase(BaseModel):
    title: str
    description: Optional[str] = None
    start_date: datetime
    end_date: datetime
    max_students: int = 10


class InternshipCreate(InternshipBase):
    pass


class InternshipResponse(InternshipBase):
    id: int
    professor_id: int
    professor_name: Optional[str] = None
    enrolled_count: int = 0
    status: str = "active"

    class Config:
        from_attributes = True


class EnrollmentCreate(BaseModel):
    internship_id: int


class EnrollmentUpdate(BaseModel):
    status: str  # approved или rejected
    comment: Optional[str] = None


class EnrollmentResponse(BaseModel):
    id: int
    internship_id: int
    internship_title: str
    student_id: int
    student_name: str
    student_group: Optional[str] = None
    status: str
    applied_at: datetime
    updated_at: datetime
    comment: Optional[str] = None

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str