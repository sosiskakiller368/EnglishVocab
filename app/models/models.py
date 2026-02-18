from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Literal
from enum import Enum
from datetime import datetime
from beanie import Document, PydanticObjectId

# Перечисление для статуса запоминания слова
class MasteryLevel(str, Enum):
    UNKNOWN = "unknown"
    LEARNING = "learning"
    MASTERED = "mastered"

# Базовая модель для документа MongoDB
class BaseDocument(Document):
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Settings:
        use_cache = True
        cache_expiration_time = 60

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }

# Документное представление слова в MongoDB
class WordDocument(BaseDocument):
    english_word: str = Field(..., description="Английское слово")
    russian_translation: str = Field(..., description="Русский перевод")
    example_sentence: str = Field(..., description="Пример использования в предложении")
    category: str = Field(..., description="Тематическая категория")

    # ИСПРАВЛЕНИЕ: Используем Settings вместо Collection
    class Settings:
        name = "words"
        use_cache = True
        cache_expiration_time = 60

    model_config = {
        "json_schema_extra": {
            "example": {
                "english_word": "persistent",
                "russian_translation": "настойчивый",
                "example_sentence": "She was persistent in her efforts to learn English.",
                "category": "character traits"
            }
        }
    }

    @validator('english_word')
    def validate_english_word(cls, v):
        if len(v.strip()) == 0:
            raise ValueError('Английское слово не может быть пустым')
        return v.strip().lower()

    @validator('russian_translation')
    def validate_russian_translation(cls, v):
        if len(v.strip()) == 0:
            raise ValueError('Русский перевод не может быть пустым')
        return v.strip()

# Модель для обновления слова
class WordUpdate(BaseModel):
    english_word: Optional[str] = None
    russian_translation: Optional[str] = None
    example_sentence: Optional[str] = None
    category: Optional[str] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "english_word": "persistent",
                "category": "character traits"
            }
        }
    }

# Документное представление прогресса пользователя
class UserProgressDocument(BaseDocument):
    user_id: int = Field(..., gt=0, description="ID пользователя")
    word_id: PydanticObjectId = Field(..., description="ID слова в MongoDB")
    mastery_level: MasteryLevel = Field(default=MasteryLevel.UNKNOWN, description="Уровень запоминания")
    last_reviewed: datetime = Field(default_factory=datetime.utcnow, description="Дата последнего повторения")
    next_review: datetime = Field(default_factory=lambda: datetime.utcnow(), description="Дата следующего повторения")

    # ИСПРАВЛЕНИЕ: Используем Settings вместо Collection
    class Settings:
        name = "user_progress"
        use_cache = True
        cache_expiration_time = 60

    model_config = {
        "json_schema_extra": {
            "example": {
                "user_id": 1,
                "word_id": "65f0c7e8d9a7b3f1a8e9c1b2",
                "mastery_level": "learning",
                "last_reviewed": "2025-01-01T10:00:00",
                "next_review": "2025-01-03T10:00:00"
            }
        }
    }

# Модель для обновления прогресса
class ProgressUpdate(BaseModel):
    mastery_level: Optional[MasteryLevel] = None
    last_reviewed: Optional[datetime] = None
    next_review: Optional[datetime] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "mastery_level": "mastered"
            }
        }
    }

# Модель для тестового вопроса
class TestQuestion(BaseModel):
    question_id: int = Field(..., gt=0)
    word_id: PydanticObjectId = Field(..., description="ID слова в MongoDB")
    question_type: Literal["translation", "fill_blank", "multiple_choice"] = Field(
        default="translation", description="Тип вопроса"
    )
    question_text: str = Field(..., description="Текст вопроса")
    correct_answer: str = Field(..., description="Правильный ответ")
    options: Optional[List[str]] = Field(None, description="Варианты ответов для multiple choice")

# Модель для теста
class TestDocument(BaseDocument):
    test_id: int = Field(..., gt=0, description="Уникальный ID теста")
    title: str = Field(..., description="Название теста")
    questions: List[TestQuestion] = Field(..., description="Список вопросов")
    category_filter: Optional[str] = Field(None, description="Фильтр по категории")
    mastery_filter: Optional[MasteryLevel] = Field(None, description="Фильтр по уровню запоминания")
    created_by: int = Field(default=1, description="ID пользователя, создавшего тест")

    # ИСПРАВЛЕНИЕ: Используем Settings вместо Collection
    class Settings:
        name = "tests"
        use_cache = True
        cache_expiration_time = 60

    model_config = {
        "json_schema_extra": {
            "example": {
                "test_id": 1,
                "title": "Character Traits Test",
                "questions": [
                    {
                        "question_id": 1,
                        "word_id": "65f0c7e8d9a7b3f1a8e9c1b2",
                        "question_type": "translation",
                        "question_text": "Translate 'persistent' to Russian",
                        "correct_answer": "настойчивый"
                    }
                ],
                "category_filter": "character traits",
                "mastery_filter": "learning",
                "created_by": 1
            }
        }
    }

# Модель для ответа на тест
class TestAnswer(BaseModel):
    question_id: int = Field(..., gt=0)
    user_answer: str = Field(..., description="Ответ пользователя")

# Модель для результатов теста
class TestResult(BaseModel):
    test_id: int = Field(..., gt=0)
    score: float = Field(..., ge=0, le=100, description="Процент правильных ответов")
    total_questions: int = Field(..., gt=0)
    correct_answers: int = Field(..., ge=0)
    incorrect_answers: List[Dict[str, Any]] = Field(default_factory=list, description="Информация о неправильных ответах")

# Документное представление категории
class CategoryDocument(BaseDocument):
    name: str = Field(..., description="Название категории")
    description: str = Field(..., description="Описание категории")
    word_count: int = Field(default=0, ge=0, description="Количество слов в категории")

    # ИСПРАВЛЕНИЕ: Используем Settings вместо Collection
    class Settings:
        name = "categories"
        use_cache = True
        cache_expiration_time = 60

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "character traits",
                "description": "Words describing personality characteristics",
                "word_count": 15
            }
        }
    }

# Модель для возвращения слова с прогрессом
class WordWithProgress(BaseModel):
    word: WordDocument
    progress: Optional[UserProgressDocument] = None

    class Config:
        arbitrary_types_allowed = True
        json_encoders = {
            PydanticObjectId: str,
        }

# Модель для категории в ответе
class CategoryResponse(BaseModel):
    name: str
    description: str
    word_count: int

    model_config = {
        "json_schema_extra": {
            "example": {
                "name": "character traits",
                "description": "Words describing personality characteristics",
                "word_count": 15
            }
        }
    }