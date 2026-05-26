from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_db
import models
from jose import JWTError, jwt
from config import SECRET_KEY, ALGORITHM

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory="app/templates")


async def get_user_from_request(request: Request, db: Session):
    # Пробуем получить токен из cookie
    token = request.cookies.get("access_token")

    # Если нет, пробуем из заголовка
    if not token:
        auth = request.headers.get("authorization")
        if auth and auth.startswith("Bearer "):
            token = auth.replace("Bearer ", "")

    if not token:
        return None

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id:
            user = db.query(models.User).filter(models.User.id == int(user_id)).first()
            return user
    except Exception as e:
        print(f"Token error in pages: {e}")
        return None
    return None


@router.get("/", response_class=HTMLResponse)
async def home(request: Request, db: Session = Depends(get_db)):
    user = await get_user_from_request(request, db)
    return templates.TemplateResponse(request,"index.html", {"user": user})


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request,"login.html", {"user": None})


@router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse(request,"register.html", {"user": None})


@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    user = await get_user_from_request(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    if user.role == "professor":
        internships = db.query(models.Internship).filter(models.Internship.professor_id == user.id).all()
        for internship in internships:
            internship.enrolled_count = db.query(models.Enrollment).filter(
                models.Enrollment.internship_id == internship.id).count()
    elif user.role == "admin":
        internships = db.query(models.Internship).all()
        for internship in internships:
            internship.enrolled_count = db.query(models.Enrollment).filter(
                models.Enrollment.internship_id == internship.id).count()
    else:  # student
        internships = db.query(models.Internship).all()
        for internship in internships:
            internship.enrolled_count = db.query(models.Enrollment).filter(
                models.Enrollment.internship_id == internship.id).count()
            is_enrolled = db.query(models.Enrollment).filter(
                models.Enrollment.student_id == user.id,
                models.Enrollment.internship_id == internship.id
            ).first()
            internship.is_enrolled = is_enrolled is not None

    return templates.TemplateResponse(request,"dashboard.html", {
        "user": user,
        "internships": internships
    })


@router.get("/create-internship", response_class=HTMLResponse)
async def create_internship_page(request: Request, db: Session = Depends(get_db)):
    user = await get_user_from_request(request, db)
    if not user or user.role not in ["professor", "admin"]:
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request, "create_internship.html", {"user": user})


@router.get("/internships", response_class=HTMLResponse)
async def internships_list_page(request: Request, db: Session = Depends(get_db)):
    user = await get_user_from_request(request, db)
    internships = db.query(models.Internship).all()
    for internship in internships:
        professor = db.query(models.User).filter(models.User.id == internship.professor_id).first()
        internship.professor_name = professor.full_name if professor else "Unknown"
        internship.enrolled_count = db.query(models.Enrollment).filter(
            models.Enrollment.internship_id == internship.id).count()

    return templates.TemplateResponse(request,"internships_list.html", {
        "user": user,
        "internships": internships
    })


@router.get("/admin", response_class=HTMLResponse)
async def admin_panel(request: Request, db: Session = Depends(get_db)):
    user = await get_user_from_request(request, db)
    if not user or user.role != "admin":
        return RedirectResponse(url="/login", status_code=303)
    return templates.TemplateResponse(request,"admin.html", {"user": user})


@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("access_token")
    return response


@router.get("/applications", response_class=HTMLResponse)
async def applications_page(request: Request, db: Session = Depends(get_db)):
    user = await get_user_from_request(request, db)
    if not user or user.role not in ["professor", "admin"]:
        return RedirectResponse(url="/login", status_code=303)

    # Получаем практики для выпадающего списка
    if user.role == "admin":
        internships = db.query(models.Internship).all()
    else:
        internships = db.query(models.Internship).filter(models.Internship.professor_id == user.id).all()

    for internship in internships:
        internship.enrolled_count = db.query(models.Enrollment).filter(
            models.Enrollment.internship_id == internship.id,
            models.Enrollment.status == "approved"
        ).count()

    return templates.TemplateResponse(request,"applications.html", {
        "user": user,
        "internships": internships
    })


@router.get("/my-applications", response_class=HTMLResponse)
async def my_applications_page(request: Request, db: Session = Depends(get_db)):
    user = await get_user_from_request(request, db)
    if not user or user.role != "student":
        return RedirectResponse(url="/login", status_code=303)

    return templates.TemplateResponse(request,"my_applications.html", {
        "user": user
    })