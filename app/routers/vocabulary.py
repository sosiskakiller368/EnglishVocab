from fastapi import APIRouter, HTTPException, status, Path
from models import WordDocument, WordUpdate, PydanticObjectId, CategoryDocument, UserProgressDocument
from typing import List
from datetime import datetime

vocabulary_router = APIRouter(prefix="/vocabulary", tags=["Vocabulary"])

@vocabulary_router.post("/", status_code=status.HTTP_201_CREATED, summary="Добавить новое слово")
async def add_word(word: WordDocument) -> dict:
    """
    Добавить новое слово в словарь
    
    - **english_word**: Английское слово
    - **russian_translation**: Русский перевод
    - **example_sentence**: Пример использования в предложении
    - **category**: Тематическая категория (character traits, food, travel, etc.)
    """
    try:
        # Сохраняем слово в MongoDB
        await word.insert()
        
        # Обновляем счетчик слов в категории
        category = await CategoryDocument.find_one({"name": word.category})
        if not category:
            # Создаем новую категорию, если ее нет
            category = CategoryDocument(
                name=word.category,
                description=f"Words related to {word.category}",
                word_count=1
            )
            await category.insert()
        else:
            # Увеличиваем счетчик слов
            await category.update({"$inc": {"word_count": 1}})
        
        return {
            "message": "Слово успешно добавлено",
            "word": word
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ошибка при добавлении слова: {str(e)}"
        )

@vocabulary_router.get("/", summary="Получить все слова")
async def get_all_words() -> dict:
    """
    Получить список всех слов в словаре
    """
    try:
        words = await WordDocument.find_all().to_list()
        return {
            "total_words": len(words),
            "words": words
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при получении слов: {str(e)}"
        )

@vocabulary_router.get("/{word_id}", summary="Получить слово по ID")
async def get_word_by_id(
    word_id: str = Path(..., title="ID слова для получения")
) -> dict:
    """
    Получить информацию о слове по его ID
    
    - **word_id**: Уникальный идентификатор слова в MongoDB (24-значный hex)
    """
    try:
        if not PydanticObjectId.is_valid(word_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Некорректный формат ID слова"
            )
        
        word = await WordDocument.get(PydanticObjectId(word_id))
        if not word:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Слово с ID {word_id} не найдено"
            )
        
        return {"word": word}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при получении слова: {str(e)}"
        )

@vocabulary_router.put("/{word_id}", summary="Обновить слово")
async def update_word(
    word_id: str = Path(..., title="ID слова для обновления"),
    word_: WordUpdate = None
) -> dict:
    """
    Обновить информацию о слове
    
    Можно обновить любые поля слова:
    - **english_word**: Английское слово
    - **russian_translation**: Русский перевод
    - **example_sentence**: Пример использования
    - **category**: Тематическая категория
    """
    try:
        if not PydanticObjectId.is_valid(word_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Некорректный формат ID слова"
            )
        
        if not word_:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нет данных для обновления"
            )
        
        word = await WordDocument.get(PydanticObjectId(word_id))
        if not word:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Слово с ID {word_id} не найдено"
            )
        
        old_category = word.category
        
        # Обновляем поля
        update_data = {k: v for k, v in word_.dict().items() if v is not None}
        for key, value in update_data.items():
            setattr(word, key, value)
        
        word.updated_at = datetime.utcnow()
        await word.save()
        
        # Обновляем счетчики категорий, если категория изменилась
        if old_category != word.category:
            old_cat = await CategoryDocument.find_one({"name": old_category})
            if old_cat:
                await old_cat.update({"$inc": {"word_count": -1}})
            
            new_cat = await CategoryDocument.find_one({"name": word.category})
            if not new_cat:
                new_cat = CategoryDocument(
                    name=word.category,
                    description=f"Words related to {word.category}",
                    word_count=1
                )
                await new_cat.insert()
            else:
                await new_cat.update({"$inc": {"word_count": 1}})
        
        return {
            "message": "Слово успешно обновлено",
            "word": word
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при обновлении слова: {str(e)}"
        )

@vocabulary_router.delete("/{word_id}", summary="Удалить слово")
async def delete_word(
    word_id: str = Path(..., title="ID слова для удаления")
) -> dict:
    """
    Удалить слово из словаря
    
    - **word_id**: Уникальный идентификатор слова в MongoDB (24-значный hex)
    """
    try:
        if not PydanticObjectId.is_valid(word_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Некорректный формат ID слова"
            )
        
        word = await WordDocument.get(PydanticObjectId(word_id))
        if not word:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Слово с ID {word_id} не найдено"
            )
        
        category_name = word.category
        
        # Удаляем связанный прогресс
        await UserProgressDocument.find({"word_id": word.id}).delete()
        
        # Удаляем само слово
        await word.delete()
        
        # Обновляем счетчик в категории
        category = await CategoryDocument.find_one({"name": category_name})
        if category and category.word_count > 0:
            await category.update({"$inc": {"word_count": -1}})
        
        return {"message": f"Слово с ID {word_id} успешно удалено"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при удалении слова: {str(e)}"
        )