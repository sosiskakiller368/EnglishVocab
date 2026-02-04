from fastapi import APIRouter, HTTPException, status, Path
from models import UserProgressDocument, ProgressUpdate, WordDocument, PydanticObjectId, WordWithProgress
from typing import List, Optional
from datetime import datetime, timedelta

progress_router = APIRouter(prefix="/progress", tags=["User Progress"])

@progress_router.get("/{user_id}/words", summary="Получить прогресс пользователя по всем словам")
async def get_user_progress(
    user_id: int = Path(..., title="ID пользователя", ge=1)
) -> dict:
    """
    Получить прогресс пользователя по всем словам
    
    - **user_id**: Уникальный идентификатор пользователя
    """
    try:
        progress_list = await UserProgressDocument.find({"user_id": user_id}).to_list()
        
        words_with_progress = []
        for progress in progress_list:
            word = await WordDocument.get(progress.word_id)
            if word:
                words_with_progress.append(WordWithProgress(word=word, progress=progress))
        
        return {
            "user_id": user_id,
            "total_words": len(words_with_progress),
            "progress": words_with_progress
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при получении прогресса: {str(e)}"
        )

@progress_router.get("/{user_id}/words/{word_id}", summary="Получить прогресс по конкретному слову")
async def get_word_progress(
    user_id: int = Path(..., title="ID пользователя", ge=1),
    word_id: str = Path(..., title="ID слова")
) -> dict:
    """
    Получить прогресс пользователя по конкретному слову
    
    - **user_id**: Уникальный идентификатор пользователя
    - **word_id**: Уникальный идентификатор слова в MongoDB
    """
    try:
        if not PydanticObjectId.is_valid(word_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Некорректный формат ID слова"
            )
        
        progress = await UserProgressDocument.find_one({
            "user_id": user_id,
            "word_id": PydanticObjectId(word_id)
        })
        
        if not progress:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Прогресс по слову с ID {word_id} для пользователя {user_id} не найден"
            )
        
        word = await WordDocument.get(PydanticObjectId(word_id))
        
        return {
            "word": word,
            "progress": progress
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при получении прогресса: {str(e)}"
        )

@progress_router.put("/{user_id}/words/{word_id}", summary="Обновить прогресс по слову")
async def update_word_progress(
    user_id: int = Path(..., title="ID пользователя", ge=1),
    word_id: str = Path(..., title="ID слова"),
    progress_: ProgressUpdate = None
) -> dict:
    """
    Обновить прогресс пользователя по слову
    
    - **mastery_level**: Уровень запоминания (unknown, learning, mastered)
    - **last_reviewed**: Дата последнего повторения (ISO формат)
    - **next_review**: Дата следующего повторения (ISO формат)
    """
    try:
        if not PydanticObjectId.is_valid(word_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Некорректный формат ID слова"
            )
        
        if not progress_:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нет данных для обновления прогресса"
            )
        
        word = await WordDocument.get(PydanticObjectId(word_id))
        if not word:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Слово с ID {word_id} не найдено"
            )
        
        progress = await UserProgressDocument.find_one({
            "user_id": user_id,
            "word_id": PydanticObjectId(word_id)
        })
        
        now = datetime.utcnow()
        
        if not progress:
            # Создаем новый прогресс
            progress = UserProgressDocument(
                user_id=user_id,
                word_id=PydanticObjectId(word_id),
                mastery_level=progress_.mastery_level or MasteryLevel.UNKNOWN,
                last_reviewed=progress_.last_reviewed or now,
                next_review=progress_.next_review or (now + timedelta(days=1))
            )
            await progress.insert()
        else:
            # Обновляем существующий прогресс
            update_data = {}
            if progress_.mastery_level is not None:
                update_data["mastery_level"] = progress_.mastery_level
            if progress_.last_reviewed is not None:
                update_data["last_reviewed"] = progress_.last_reviewed
            if progress_.next_review is not None:
                update_data["next_review"] = progress_.next_review
            
            if update_data:
                update_data["updated_at"] = now
                await progress.update({"$set": update_data})
        
        updated_progress = await UserProgressDocument.get(progress.id)
        
        return {
            "message": "Прогресс успешно обновлен",
            "progress": updated_progress
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при обновлении прогресса: {str(e)}"
        )

@progress_router.get("/{user_id}/review", summary="Получить слова для повторения сегодня")
async def get_words_for_review(
    user_id: int = Path(..., title="ID пользователя", ge=1)
) -> dict:
    """
    Получить список слов, которые нужно повторить сегодня
    
    - **user_id**: Уникальный идентификатор пользователя
    """
    try:
        today = datetime.utcnow().date()
        start_of_day = datetime(today.year, today.month, today.day)
        
        progress_list = await UserProgressDocument.find({
            "user_id": user_id,
            "next_review": {"$lte": start_of_day + timedelta(days=1)}
        }).to_list()
        
        words_for_review = []
        for progress in progress_list:
            word = await WordDocument.get(progress.word_id)
            if word:
                words_for_review.append({
                    "word": word,
                    "progress": progress
                })
        
        return {
            "user_id": user_id,
            "words_for_review": words_for_review,
            "total_words": len(words_for_review)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при получении слов для повторения: {str(e)}"
        )