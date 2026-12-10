from app.database import Base, async_engine
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from app.routers import categories, products


@asynccontextmanager
async def lifespan(_: FastAPI):
    print("запуск приложения")
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(
    title="FastAPI Интернет-магазин",
    version="0.1.0",
    lifespan=lifespan
)

# Подключаем маршруты категорий
app.include_router(categories.router)
app.include_router(products.router)


# Корневой эндпоинт для проверки
@app.get("/")
async def root():
    """
    Корневой маршрут, подтверждающий, что API работает.
    """
    return {"message": "Добро пожаловать в API интернет-магазина!"}



if __name__ == "__main__":
    uvicorn.run("app.main:app", reload=True)