\# ContextualSearch



Вебзастосунок контекстуального пошуку інформації на основі її семантичного представлення.





\## Функціональні можливості



\- Семантичний та лексичний пошук повідомлень.

\- Підтримка методів TF-IDF, MiniLM, E5-small, E5-base та BGE-M3.

\- Фільтрація за джерелом і датою публікації.

\- Ранжування за косинусною близькістю.

\- Налаштування кількості результатів.

\- Перегляд архіву повідомлень.

\- Перегляд результатів експериментального оцінювання.



\## Використані технології



\- C#, ASP.NET Core MVC, Razor.

\- Entity Framework Core, SQL Server LocalDB.

\- HTML, CSS, JavaScript.

\- Python, FastAPI, Uvicorn.

\- Sentence Transformers, PyTorch, NumPy, scikit-learn.



\## Набір даних



Aisberg Telegram News UA — підготовлена вибірка з 3000 повідомлень та 11 джерел.



Підготовлений датасет: Dataset/news\_dataset.json.

Векторні представлення зберігаються в папці Embeddings.

Матеріали дослідження зберігаються в папці Evaluation.



\## Середовище розробки



\- Windows.

\- Visual Studio.

\- .NET SDK 9.0.314.

\- Python 3.12.7.

\- SQL Server LocalDB.

\- .NET Runtime відповідно до TargetFramework проєкту.



\## Встановлення залежностей



У командному рядку в папці проєкту виконати:



&#x20;   py -3.12 -m venv .venv

&#x20;   .venv\\Scripts\\activate

&#x20;   python -m pip install -r requirements.txt

&#x20;   python -m pip check



Якщо віртуальне середовище вже створено, достатньо його активувати.



\## Запуск пошукового сервісу



&#x20;   .venv\\Scripts\\activate

&#x20;   python -m uvicorn search\_api:app --host 127.0.0.1 --port 8000



Перевірка стану API:

http://127.0.0.1:8000/health



Документація API:

http://127.0.0.1:8000/docs



\## Запуск вебзастосунку



1\. Відкрити ContextualSearch.sln у Visual Studio.

2\. Перевірити налаштування appsettings.json.

3\. Запустити Python-сервіс.

4\. Запустити вебзастосунок клавішею 
