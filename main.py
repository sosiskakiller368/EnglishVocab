from fastapi import FastAPI
from contextlib import asynccontextmanager
from database import init_db, close_db
from routers.vocabulary import vocabulary_router
from routers.progress import progress_router
from routers.testing import testing_router
from routers.categories import categories_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Запуск приложения
    print(" Запуск приложения EnglishVocab...")
    await init_db()
    yield
    # Остановка приложения
    print(" Остановка приложения EnglishVocab...")
    await close_db()

app = FastAPI(
    title="EnglishVocab API",
    description="API для персонального тренажёра изучения английских слов с MongoDB",
    version="1.0.0",
    contact={
        "name": "Юнусов Динислам",
        "email": "your.email@example.com"
    },
    lifespan=lifespan
)

@app.get("/", summary="Приветственное сообщение")
async def welcome() -> dict:
    return {
        "message": "Добро пожаловать в EnglishVocab API!",
        "author": "Юнусов Динислам",
        "description": "Персональный тренажёр для изучения английских слов",
        "database": "MongoDB",
        "endpoints": [
            "/vocabulary - Управление словарём",
            "/progress - Отслеживание прогресса",
            "/testing - Тестирование знаний",
            "/categories - Тематические категории"
        ],
        "documentation": [
            "/docs - Swagger UI",
            "/redoc - ReDoc"
        ]
    }

# Подключение роутеров
app.include_router(vocabulary_router)
app.include_router(progress_router)
app.include_router(testing_router)
app.include_router(categories_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)