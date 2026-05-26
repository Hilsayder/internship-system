from fastapi import APIRouter, Depends, HTTPException, status, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_db
from auth import get_password_hash, authenticate_user, create_access_token
import models
import schemas

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=schemas.UserResponse)
def register(user_data: schemas.UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(models.User).filter(models.User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed = get_password_hash(user_data.password)

    print(f"Registering new user:")
    print(f"  Email: {user_data.email}")
    print(f"  Role: {user_data.role}")

    db_user = models.User(
        email=user_data.email,
        full_name=user_data.full_name,
        hashed_password=hashed,
        role=user_data.role,
        group=user_data.group if user_data.role == "student" else None,
        department=user_data.department if user_data.role == "professor" else None
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    print(f"User created with ID: {db_user.id}, Role: {db_user.role}")
    return db_user


@router.post("/login")
def login(
        response: Response,
        form_data: OAuth2PasswordRequestForm = Depends(),
        db: Session = Depends(get_db)
):
    user = authenticate_user(db, form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    access_token = create_access_token(data={"sub": str(user.id)})


    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=86400,
        path="/"
    )

    return {"access_token": access_token, "token_type": "bearer", "user_id": user.id, "role": user.role}