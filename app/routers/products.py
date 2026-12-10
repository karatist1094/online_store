from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from app.db_depends import get_async_db
from app.schemas import Product as ProductSchema
from app.schemas import ProductCreate
from app.models.products import Product as ProductModel
from app.models.categories import Category as CategoryModel


# Создаём маршрутизатор для товаров
router = APIRouter(
    prefix="/products",
    tags=["products"],
)


@router.get("/", response_model=list[ProductSchema], status_code=status.HTTP_200_OK)
async def get_all_products(db: AsyncSession=Depends(get_async_db)):
    """
    Возвращает список всех товаров.
    """
    db_products = await db.scalars(select(ProductModel).where(ProductModel.is_active==True))
    result = db_products.all()
    return result


@router.post("/", response_model=ProductSchema, status_code=status.HTTP_201_CREATED)
async def create_product(new_product: ProductCreate, db: AsyncSession=Depends(get_async_db)):
    """
    Создаёт новый товар.
    """
    if new_product.category_id is not None:
        stmt = await db.scalars(select(CategoryModel).where(
            CategoryModel.id ==new_product.category_id,
                        CategoryModel.is_active==True))
        check_category_id = stmt.first()
        if check_category_id is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Category not found or inactive")

    db_new_product = ProductModel(**new_product.model_dump())
    db.add(db_new_product)
    await db.commit()
    await db.refresh(db_new_product)
    return db_new_product


@router.get("/category/{category_id}", response_model=list[ProductSchema], status_code=status.HTTP_200_OK)
async def get_products_by_category(category_id: int, db: AsyncSession = Depends(get_async_db)):
    """
    Возвращает список товаров в указанной категории по её ID.
    """
    db_products = await db.scalars(select(ProductModel).where(
        ProductModel.is_active==True, ProductModel.category_id==category_id))
    result = db_products.all()

    checker = await db.scalars(select(CategoryModel).where(CategoryModel.id==category_id))
    check_category = checker.first()
    if check_category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Category not found or inactive")

    return result


@router.get("/{product_id}", response_model=ProductSchema, status_code=status.HTTP_200_OK)
async def get_product(product_id: int, db: AsyncSession = Depends(get_async_db)):
    """
    Возвращает детальную информацию о товаре по его ID.
    """
    db_product = await db.scalars(select(ProductModel).where(
        ProductModel.id==product_id, ProductModel.is_active==True))
    result = db_product.first()
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Product not found or inactive")

    checker = await db.scalars(select(CategoryModel).where(
        CategoryModel.id==result.category_id, CategoryModel.is_active==True))
    check_category = checker.first()
    if check_category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Category not found or inactive")
    return result


@router.put("/{product_id}", response_model=ProductSchema, status_code=status.HTTP_200_OK)
async def update_product(upd_product: ProductCreate, product_id: int, db: AsyncSession = Depends(get_async_db)):
    """
    Обновляет товар по его ID.
    """
    # product - проверка на то, есть ли изменяемый обьект в бд
    result = await db.scalars(select(ProductModel).where(
        ProductModel.id==product_id, ProductModel.is_active==True))
    product = result.first()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Product not found or inactive")


    checker = await db.scalars(select(CategoryModel).where(
        CategoryModel.id==upd_product.category_id, CategoryModel.is_active==True))
    category = checker.first()
    if category is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Category not found or inactive")

    await db.execute(update(ProductModel)
               .where(ProductModel.id==product_id)
               .values(**upd_product.model_dump()))
    await db.commit()

    updated_product_corut = await db.scalars(select(ProductModel)
    .where(ProductModel.id==product_id, ProductModel.is_active==True))

    updated_product = updated_product_corut.first()
    return updated_product


@router.delete("/{product_id}", status_code=status.HTTP_200_OK)
async def delete_product(product_id: int, db: AsyncSession = Depends(get_async_db)):
    """
    Удаляет товар по его ID.
    """
    result = await db.scalars(select(ProductModel)
               .where(ProductModel.id==product_id, ProductModel.is_active==True))
    product = result.first()
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Product not found or inactive")

    await db.execute(update(ProductModel)
               .where(ProductModel.id==product_id)
               .values(is_active=False))

    await db.commit()
    return {"status": "success", "message": "Product marked as inactive"}

