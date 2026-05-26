from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import engine, Base
from routers import auth, internships, pages, admin

# Создаем таблицы в БД
Base.metadata.create_all(bind=engine)

# Создаем админа по умолчанию (если нет)
from database import SessionLocal
import models
from auth import get_password_hash

db = SessionLocal()
admin_exists = db.query(models.User).filter(models.User.role == "admin").first()
if not admin_exists:
    admin_user = models.User(
        email="admin@university.ru",
        full_name="Администратор",
        hashed_password=get_password_hash("admin123"),
        role="admin",
        is_active=True
    )
    db.add(admin_user)
    db.commit()
    print("✅ Админ создан: admin@university.ru / admin123")
db.close()

app = FastAPI(title="University Internship System")

# Подключаем статику
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Подключаем роутеры
app.include_router(auth.router)
app.include_router(internships.router)
app.include_router(admin.router)
app.include_router(pages.router)

@app.get("/api/health")
def health():
    return {"message": "Internship System API"}

@app.exception_handler(404)
async def not_found(request: Request, exc):
    templates = Jinja2Templates(directory="app/templates")
    return templates.TemplateResponse(request, "404.html", status_code=404)