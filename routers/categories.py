from fastapi import APIRouter, HTTPException, status, Path
from models import CategoryDocument, WordDocument, PydanticObjectId
from typing import List

categories_router = APIRouter(prefix="/categories", tags=["Categories"])

@categories_router.get("/", summary="Получить все категории")
async def get_all_categories() -> dict:
    """
    Получить список всех доступных категорий слов
    """
    try:
        categories = await CategoryDocument.find_all().to_list()
        return {
            "categories": categories,
            "total_categories": len(categories)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при получении категорий: {str(e)}"
        )

@categories_router.get("/{category_name}", summary="Получить слова в категории")
async def get_words_by_category(
    category_name: str = Path(..., title="Название категории")
) -> dict:
    """
    Получить все слова в указанной категории
    
    - **category_name**: Название категории (character traits, food, travel, etc.)
    """
    try:
        category = await CategoryDocument.find_one({"name": category_name})
        if not category:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Категория '{category_name}' не найдена"
            )
        
        words = await WordDocument.find({"category": category_name}).to_list()
        
        if not words:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Категория '{category_name}' не содержит слов"
            )
        
        return {
            "category": category_name,
            "words_count": len(words),
            "words": words
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при получении слов в категории: {str(e)}"
        )