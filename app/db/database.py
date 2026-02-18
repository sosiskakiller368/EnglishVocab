from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
import os
from dotenv import load_dotenv
from models import WordDocument, UserProgressDocument, TestDocument, CategoryDocument
from datetime import datetime, timedelta

# Загрузка переменных окружения
load_dotenv()

# Глобальная переменная для клиента MongoDB
mongodb_client = None

async def init_db():
    """Инициализация подключения к MongoDB"""
    global mongodb_client
    
    mongodb_url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    mongodb_database = os.getenv("MONGODB_DATABASE", "english_vocab")
    
    # Создание асинхронного клиента MongoDB
    mongodb_client = AsyncIOMotorClient(mongodb_url)
    
    # Инициализация Beanie ODM
    await init_beanie(
        database=mongodb_client[mongodb_database],
        document_models=[
            WordDocument,
            UserProgressDocument,
            TestDocument,
            CategoryDocument
        ]
    )
    
    print(f" MongoDB подключена к базе: {mongodb_database}")
    print(f" URL подключения: {mongodb_url}")
    
    # Инициализация тестовых данных
    await initialize_sample_data()

async def close_db():
    """Закрытие подключения к MongoDB"""
    global mongodb_client
    if mongodb_client:
        mongodb_client.close()
        print(" Подключение к MongoDB закрыто")

async def initialize_sample_data():
    """Инициализация базы тестовыми данными"""
    word_count = await WordDocument.count()
    
    if word_count == 0:
        print(" Инициализация базы данных тестовыми данными...")
        
        # Тестовые слова
        sample_words = [
            {
                "english_word": "persistent",
                "russian_translation": "настойчивый",
                "example_sentence": "She was persistent in her efforts to learn English.",
                "category": "character traits"
            },
            {
                "english_word": "ambitious",
                "russian_translation": "амбициозный",
                "example_sentence": "He is an ambitious young entrepreneur.",
                "category": "character traits"
            },
            {
                "english_word": "diligent",
                "russian_translation": "усердный",
                "example_sentence": "She is a diligent student who always completes her homework.",
                "category": "character traits"
            },
            {
                "english_word": "restaurant",
                "russian_translation": "ресторан",
                "example_sentence": "We had dinner at a nice Italian restaurant.",
                "category": "food"
            },
            {
                "english_word": "delicious",
                "russian_translation": "вкусный",
                "example_sentence": "This cake is delicious!",
                "category": "food"
            },
            {
                "english_word": "journey",
                "russian_translation": "путешествие",
                "example_sentence": "Their journey across Europe was unforgettable.",
                "category": "travel"
            },
            {
                "english_word": "destination",
                "russian_translation": "пункт назначения",
                "example_sentence": "Paris is a popular tourist destination.",
                "category": "travel"
            }
        ]
        
        # Добавление слов
        for word_data in sample_words:
            word_doc = WordDocument(**word_data)
            await word_doc.insert()
        
        # Создание категорий
        categories = ["character traits", "food", "travel"]
        for category_name in categories:
            category_doc = CategoryDocument(
                name=category_name,
                description=f"Words related to {category_name}",
                word_count=0
            )
            await category_doc.insert()
        
        # Обновление счетчиков слов в категориях
        for category in categories:
            count = await WordDocument.find({"category": category}).count()
            await CategoryDocument.find_one({"name": category}).update({"$set": {"word_count": count}})
        
        # Создание тестового прогресса для пользователя (user_id=1)
        sample_progress = [
            {
                "user_id": 1,
                "word_id": (await WordDocument.find_one({"english_word": "persistent"})).id,
                "mastery_level": "learning",
                "last_reviewed": datetime(2025, 1, 1, 10, 0, 0),
                "next_review": datetime(2025, 1, 3, 10, 0, 0)
            },
            {
                "user_id": 1,
                "word_id": (await WordDocument.find_one({"english_word": "ambitious"})).id,
                "mastery_level": "unknown",
                "last_reviewed": datetime(2025, 1, 1, 10, 0, 0),
                "next_review": datetime(2025, 1, 2, 10, 0, 0)
            },
            {
                "user_id": 1,
                "word_id": (await WordDocument.find_one({"english_word": "diligent"})).id,
                "mastery_level": "mastered",
                "last_reviewed": datetime(2025, 1, 1, 10, 0, 0),
                "next_review": datetime(2025, 1, 10, 10, 0, 0)
            }
        ]
        
        for progress_data in sample_progress:
            progress_doc = UserProgressDocument(**progress_data)
            await progress_doc.insert()
        
        print(" Тестовые данные успешно добавлены в базу")
    else:
        print(f"База данных уже содержит {word_count} слов. Тестовые данные не добавлены")