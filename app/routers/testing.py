from fastapi import APIRouter, HTTPException, status, Path
from models import TestDocument, TestQuestion, TestAnswer, TestResult, WordDocument, CategoryDocument, MasteryLevel, PydanticObjectId, UserProgressDocument
from typing import List, Optional
from datetime import datetime, timedelta

testing_router = APIRouter(prefix="/testing", tags=["Testing"])

@testing_router.get("/categories", summary="Получить доступные категории для тестов")
async def get_test_categories() -> dict:
    """
    Получить список доступных категорий для создания тестов
    """
    try:
        categories = await CategoryDocument.find_all().to_list()
        return {
            "available_categories": categories,
            "total_categories": len(categories)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при получении категорий: {str(e)}"
        )

@testing_router.post("/create", summary="Создать новый тест")
async def create_test(
    category_filter: Optional[str] = None,
    mastery_filter: Optional[MasteryLevel] = None,
    user_id: int = 1
) -> dict:
    """
    Создать новый тест на основе фильтров
    
    - **category_filter**: Категория слов для теста (character traits, food, etc.)
    - **mastery_filter**: Уровень запоминания слов (unknown, learning, mastered)
    - **user_id**: ID пользователя (по умолчанию 1)
    """
    try:
        # Определяем следующий ID теста
        last_test = await TestDocument.find_all().sort("-test_id").limit(1).to_list()
        next_test_id = last_test[0].test_id + 1 if last_test else 1
        
        # Формируем запрос для поиска слов
        query = {}
        if category_filter:
            query["category"] = category_filter
        
        # Получаем слова
        words = await WordDocument.find(query).to_list()
        
        # Фильтруем по уровню мастерства
        if mastery_filter:
            filtered_words = []
            for word in words:
                progress = await UserProgressDocument.find_one({
                    "user_id": user_id,
                    "word_id": word.id
                })
                if progress and progress.mastery_level == mastery_filter:
                    filtered_words.append(word)
            words = filtered_words
        
        # Ограничиваем до 5 слов
        words = words[:5]
        
        if not words:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Не найдено слов для создания теста с указанными параметрами"
            )
        
        # Создаем вопросы
        questions = []
        for i, word in enumerate(words):
            questions.append(TestQuestion(
                question_id=i+1,
                word_id=word.id,
                question_type="translation",
                question_text=f"Translate '{word.english_word}' to Russian",
                correct_answer=word.russian_translation
            ))
        
        # Создаем тест
        test = TestDocument(
            test_id=next_test_id,
            title=f"Vocabulary Test - {category_filter or 'All Categories'}",
            questions=questions,
            category_filter=category_filter,
            mastery_filter=mastery_filter,
            created_by=user_id
        )
        
        await test.insert()
        
        return {
            "message": "Тест успешно создан",
            "test": test
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при создании теста: {str(e)}"
        )

@testing_router.get("/tests/{test_id}", summary="Получить тест по ID")
async def get_test_by_id(
    test_id: int = Path(..., title="ID теста", ge=1)
) -> dict:
    """
    Получить информацию о тесте по его ID
    
    - **test_id**: Уникальный идентификатор теста
    """
    try:
        test = await TestDocument.find_one({"test_id": test_id})
        if not test:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Тест с ID {test_id} не найден"
            )
        
        return {"test": test}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при получении теста: {str(e)}"
        )

@testing_router.post("/tests/{test_id}/evaluate", summary="Оценить результаты теста")
async def evaluate_test_results(
    test_id: int = Path(..., title="ID теста", ge=1),
    answers: List[TestAnswer] = [],
    user_id: int = 1
) -> dict:
    """
    Оценить результаты теста на основе ответов пользователя
    
    - **test_id**: Уникальный идентификатор теста
    - **answers**: Список ответов пользователя
      - **question_id**: ID вопроса
      - **user_answer**: Ответ пользователя
    - **user_id**: ID пользователя (по умолчанию 1)
    """
    try:
        if not answers:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нет ответов для оценки"
            )
        
        test = await TestDocument.find_one({"test_id": test_id})
        if not test:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Тест с ID {test_id} не найден"
            )
        
        correct_count = 0
        incorrect_answers = []
        
        for answer in answers:
            question = next((q for q in test.questions if q.question_id == answer.question_id), None)
            if question:
                word = await WordDocument.get(question.word_id)
                if not word:
                    continue
                
                user_answer = answer.user_answer.strip().lower()
                correct_answer = question.correct_answer.strip().lower()
                
                if user_answer == correct_answer:
                    correct_count += 1
                else:
                    incorrect_answers.append({
                        "question_id": answer.question_id,
                        "user_answer": answer.user_answer,
                        "correct_answer": question.correct_answer,
                        "word": word
                    })
                    
                    # Обновляем прогресс для неправильных ответов
                    progress = await UserProgressDocument.find_one({
                        "user_id": user_id,
                        "word_id": question.word_id
                    })
                    
                    if progress:
                        if progress.mastery_level != MasteryLevel.UNKNOWN:
                            progress.mastery_level = MasteryLevel.LEARNING
                            progress.next_review = datetime.utcnow() + timedelta(days=1)
                            progress.updated_at = datetime.utcnow()
                            await progress.save()
        
        total_questions = len(test.questions)
        score = (correct_count / total_questions) * 100 if total_questions > 0 else 0
        
        result = TestResult(
            test_id=test_id,
            score=score,
            total_questions=total_questions,
            correct_answers=correct_count,
            incorrect_answers=incorrect_answers
        )
        
        return {
            "message": "Результаты теста оценены",
            "result": result
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Ошибка при оценке результатов теста: {str(e)}"
        )