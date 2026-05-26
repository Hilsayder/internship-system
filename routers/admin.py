from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_db
import models
import schemas
from auth import get_current_user

router = APIRouter(prefix="/api/admin", tags=["admin"])


def check_admin(current_user):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")


@router.get("/users", response_model=List[schemas.UserResponse])
def get_all_users(
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    check_admin(current_user)
    users = db.query(models.User).all()
    return users


@router.get("/users/{user_id}")
def get_user_details(
        user_id: int,
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    check_admin(current_user)
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/users/{user_id}/toggle-status")
def toggle_user_status(
        user_id: int,
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    check_admin(current_user)
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_active = not user.is_active
    db.commit()
    return {"message": f"User {user.email} status changed to {user.is_active}"}


@router.delete("/users/{user_id}")
def delete_user(
        user_id: int,
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    check_admin(current_user)
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot delete yourself")

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db.delete(user)
    db.commit()
    return {"message": f"User {user.email} deleted"}


@router.get("/stats")
def get_statistics(
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    check_admin(current_user)

    total_students = db.query(models.User).filter(models.User.role == "student").count()
    total_professors = db.query(models.User).filter(models.User.role == "professor").count()
    total_internships = db.query(models.Internship).count()
    active_internships = db.query(models.Internship).filter(models.Internship.status == "active").count()
    total_applications = db.query(models.Enrollment).count()
    approved_applications = db.query(models.Enrollment).filter(models.Enrollment.status == "approved").count()

    return {
        "total_students": total_students,
        "total_professors": total_professors,
        "total_internships": total_internships,
        "active_internships": active_internships,
        "total_applications": total_applications,
        "approved_applications": approved_applications
    }


@router.get("/all-enrollments", response_model=List[schemas.EnrollmentResponse])
def get_all_enrollments(
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    check_admin(current_user)
    enrollments = db.query(models.Enrollment).all()

    result = []
    for e in enrollments:
        internship = db.query(models.Internship).filter(models.Internship.id == e.internship_id).first()
        student = db.query(models.User).filter(models.User.id == e.student_id).first()
        result.append(schemas.EnrollmentResponse(
            id=e.id,
            internship_id=e.internship_id,
            internship_title=internship.title if internship else "Unknown",
            student_id=student.id if student else 0,
            student_name=student.full_name if student else "Unknown",
            student_group=student.group if student else None,
            status=e.status,
            applied_at=e.applied_at,
            updated_at=e.updated_at,
            comment=e.comment
        ))
    return result