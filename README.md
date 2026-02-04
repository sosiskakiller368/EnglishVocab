# EnglishVocab API с MongoDB

Персональный тренажёр для изучения английских слов на FastAPI с MongoDB.

## 🗃️ Требования

- Python 3.9+
- MongoDB 6.0+
- Git

## ⚙️ Установка MongoDB

### Windows
1. Скачайте установщик с [официального сайта](https://www.mongodb.com/try/download/community)
2. Запустите установщик и следуйте инструкциям
3. Запустите MongoDB Compass (входит в комплект)

### Linux (Ubuntu/Debian)
```bash
sudo apt-get update
sudo apt-get install -y mongodb-org
sudo systemctl start mongod
sudo systemctl enable mongod