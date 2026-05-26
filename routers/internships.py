from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_db
import models
import schemas
from auth import get_current_user

router = APIRouter(prefix="/api/internships", tags=["internships"])


@router.post("/", response_model=schemas.InternshipResponse)
def create_internship(
        internship: schemas.InternshipCreate,
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    # Проверка прав
    if current_user.role not in ["professor", "admin"]:
        raise HTTPException(status_code=403, detail="Only professors and admins can create internships")

    # Создаем практику
    db_internship = models.Internship(
        title=internship.title,
        description=internship.description,
        start_date=internship.start_date,
        end_date=internship.end_date,
        max_students=internship.max_students,
        professor_id=current_user.id,
        status="active"
    )
    db.add(db_internship)
    db.commit()
    db.refresh(db_internship)

    # Формируем ответ
    return schemas.InternshipResponse(
        id=db_internship.id,
        title=db_internship.title,
        description=db_internship.description,
        start_date=db_internship.start_date,
        end_date=db_internship.end_date,
        max_students=db_internship.max_students,
        professor_id=current_user.id,
        professor_name=current_user.full_name,
        enrolled_count=0,
        status=db_internship.status
    )


@router.get("/", response_model=List[schemas.InternshipResponse])
def list_internships(
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user),
        status: Optional[str] = Query(None)
):
    query = db.query(models.Internship)
    if status:
        query = query.filter(models.Internship.status == status)

    internships = query.all()
    result = []
    for i in internships:
        enrolled = db.query(models.Enrollment).filter(
            models.Enrollment.internship_id == i.id,
            models.Enrollment.status == "approved"
        ).count()
        professor = db.query(models.User).filter(models.User.id == i.professor_id).first()
        result.append(schemas.InternshipResponse(
            id=i.id,
            title=i.title,
            description=i.description,
            start_date=i.start_date,
            end_date=i.end_date,
            max_students=i.max_students,
            professor_id=i.professor_id,
            professor_name=professor.full_name if professor else "Unknown",
            enrolled_count=enrolled,
            status=i.status
        ))
    return result


@router.get("/my-enrollments", response_model=List[schemas.EnrollmentResponse])
def get_my_enrollments(
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    enrollments = db.query(models.Enrollment).filter(
        models.Enrollment.student_id == current_user.id
    ).all()

    result = []
    for e in enrollments:
        internship = db.query(models.Internship).filter(models.Internship.id == e.internship_id).first()
        result.append(schemas.EnrollmentResponse(
            id=e.id,
            internship_id=e.internship_id,
            internship_title=internship.title if internship else "Unknown",
            student_id=current_user.id,
            student_name=current_user.full_name,
            student_group=current_user.group,
            status=e.status,
            applied_at=e.applied_at,
            updated_at=e.updated_at,
            comment=e.comment
        ))
    return result


@router.get("/{internship_id}/applications", response_model=List[schemas.EnrollmentResponse])
def get_applications(
        internship_id: int,
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    print(f"=== GET APPLICATIONS CALLED for internship {internship_id} ===")

    internship = db.query(models.Internship).filter(models.Internship.id == internship_id).first()
    if not internship:
        print(f"Internship {internship_id} not found")
        raise HTTPException(status_code=404, detail="Internship not found")

    print(f"Current user: {current_user.email}, role: {current_user.role}")
    print(f"Internship professor_id: {internship.professor_id}")

    # Проверка прав
    if current_user.role == "admin":
        print("Admin access granted")
    elif current_user.role == "professor" and internship.professor_id == current_user.id:
        print("Professor access granted")
    else:
        print("Access denied")
        raise HTTPException(status_code=403, detail="Access denied")

    enrollments = db.query(models.Enrollment).filter(
        models.Enrollment.internship_id == internship_id
    ).all()

    print(f"Found {len(enrollments)} enrollments")

    result = []
    for e in enrollments:
        student = db.query(models.User).filter(models.User.id == e.student_id).first()
        print(f"  Enrollment {e.id}: student {student.email}, status {e.status}")
        result.append(schemas.EnrollmentResponse(
            id=e.id,
            internship_id=internship_id,
            internship_title=internship.title,
            student_id=student.id,
            student_name=student.full_name,
            student_group=student.group,
            status=e.status,
            applied_at=e.applied_at,
            updated_at=e.updated_at,
            comment=e.comment
        ))

    print(f"Returning {len(result)} applications")
    return result

@router.put("/applications/{application_id}")
def update_application(
        application_id: int,
        update_data: schemas.EnrollmentUpdate,
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    enrollment = db.query(models.Enrollment).filter(models.Enrollment.id == application_id).first()
    if not enrollment:
        raise HTTPException(status_code=404, detail="Application not found")

    internship = db.query(models.Internship).filter(models.Internship.id == enrollment.internship_id).first()

    if current_user.role not in ["admin", "professor"] or (
            current_user.role == "professor" and internship.professor_id != current_user.id):
        raise HTTPException(status_code=403, detail="Access denied")

    enrollment.status = update_data.status
    enrollment.comment = update_data.comment
    enrollment.updated_at = datetime.utcnow()

    db.commit()
    return {"message": f"Application {update_data.status}"}


@router.post("/{internship_id}/enroll")
def enroll_student(
        internship_id: int,
        db: Session = Depends(get_db),
        current_user=Depends(get_current_user)
):
    print(f"=== ENROLL STUDENT CALLED ===")
    print(f"Student: {current_user.email}, role: {current_user.role}")
    print(f"Internship ID: {internship_id}")

    if current_user.role != "student":
        print(f"ERROR: User role is {current_user.role}, not student")
        raise HTTPException(status_code=403, detail="Only students can enroll")

    internship = db.query(models.Internship).filter(models.Internship.id == internship_id).first()
    if not internship:
        print(f"Internship {internship_id} not found")
        raise HTTPException(status_code=404, detail="Internship not found")

    if internship.status == "closed":
        print(f"Internship {internship_id} is closed")
        raise HTTPException(status_code=400, detail="Internship is closed")

    existing = db.query(models.Enrollment).filter(
        models.Enrollment.student_id == current_user.id,
        models.Enrollment.internship_id == internship_id
    ).first()
    if existing:
        print(f"Student already applied, status: {existing.status}")
        raise HTTPException(status_code=400, detail="Already applied")

    approved_count = db.query(models.Enrollment).filter(
        models.Enrollment.internship_id == internship_id,
        models.Enrollment.status == "approved"
    ).count()

    if approved_count >= internship.max_students:
        print(f"No available spots: {approved_count}/{internship.max_students}")
        raise HTTPException(status_code=400, detail="No available spots")

    enrollment = models.Enrollment(
        student_id=current_user.id,
        internship_id=internship_id,
        status="pending"
    )
    db.add(enrollment)
    db.commit()

    print(f"✅ Enrollment created with ID: {enrollment.id}")
    return {"message": "Enrollment request sent"}