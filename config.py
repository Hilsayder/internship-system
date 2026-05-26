# app/config.py
import secrets

# Единый секретный ключ для всего приложения
SECRET_KEY = "my-very-secret-key-for-university-internship-system-2024"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 43200  # 30 дней