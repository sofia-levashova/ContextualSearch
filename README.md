# ContextualSearch

Вебзастосунок для контекстуального пошуку інформації на основі її семантичного представлення.

## Функціональні можливості

- Лексичний (TF-IDF) та семантичний пошук за змістом повідомлень.
- Підтримка моделей MiniLM, E5-small, E5-base та BGE-M3.
- Фільтрація за джерелом і датою публікації.
- Ранжування за косинусною подібністю.
- Налаштування кількості результатів пошуку.
- Перегляд архіву повідомлень.
- Перегляд результатів експериментального дослідження.

## Використані технології

- C#, ASP.NET Core MVC, Razor.
- Entity Framework Core 8.0.33, SQL Server LocalDB.
- HTML, CSS, JavaScript.
- Python, FastAPI, Uvicorn.
- Sentence Transformers, PyTorch, NumPy, scikit-learn.

## Набір даних

Aisberg Telegram News UA — підготовлена вибірка з 3000 новинних повідомлень з 11 джерел.

- `ContextualSearch/Dataset/` — інформаційна колекція.
- `ContextualSearch/Embeddings/` — пошукові представлення.
- `ContextualSearch/Evaluation/` — матеріали та результати експериментального дослідження.

Інформація про джерело даних наведена у файлі [DATASET.md](DATASET.md).

## Системні вимоги

- Windows.
- Visual Studio з підтримкою ASP.NET Core.
- .NET 8 SDK або сумісний SDK.
- ASP.NET Core Runtime 8.0.
- Python 3.12.
- SQL Server LocalDB.
- Підключення до Інтернету для встановлення залежностей та завантаження моделей.

## Встановлення залежностей

У PowerShell з кореневої папки репозиторію виконати:

```powershell
cd ContextualSearch
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
```

## Запуск пошукового сервісу

У папці проєкту `ContextualSearch` виконати:

```powershell
.\.venv\Scripts\python.exe -m uvicorn search_api:app --host 127.0.0.1 --port 8000
```

- Перевірка стану API: http://127.0.0.1:8000/health
- Документація API: http://127.0.0.1:8000/docs

## Запуск вебзастосунку

1. Відкрити `ContextualSearch.sln` у Visual Studio.
2. Переконатися, що встановлено SQL Server LocalDB.
3. Перевірити налаштування підключення в `appsettings.json`.
4. Запустити пошуковий Python-сервіс.
5. Запустити вебзастосунок клавішею F5.

Адреса вебзастосунку: https://localhost:7153/

## Ініціалізація бази даних

Під час запуску вебзастосунку автоматично виконуються міграції Entity Framework Core та створюється база даних `ContextualSearchDb`, якщо вона відсутня.

За відсутності записів у таблиці новинних повідомлень здійснюється імпорт даних із файлу `Dataset/news_dataset.json`. Ручне виконання міграцій та імпорту не потрібне.

## Особливості першого запуску

Готові пошукові представлення містяться в репозиторії та не потребують повторної генерації.

За відсутності моделей у локальному кеші їх завантаження здійснюється з Hugging Face. Перший пошуковий запит із використанням відповідної семантичної моделі може потребувати додаткового часу.
