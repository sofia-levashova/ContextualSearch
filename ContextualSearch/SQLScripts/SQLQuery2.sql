DELETE FROM dbo.NewsMessages
WHERE Source IN (
    N'Тестове джерело 1',
    N'Тестове джерело 2',
    N'Тестове джерело 3',
    N'Тестове джерело 4'
);