
using System;
using System.Collections.Generic;

namespace ContextualSearch.Models
{
    public class ArchiveViewModel
    {
        // Параметри фільтрації
        public string? Source { get; set; }

        public DateTime? DateFrom { get; set; }

        public DateTime? DateTo { get; set; }

        // Доступні джерела інформації
        public List<string> AvailableSources { get; set; } = new();

        // Інформаційні повідомлення
        public List<NewsMessage> Messages { get; set; } = new();

        // Загальна статистика інформаційного масиву
        public int DatasetCount { get; set; }

        public int SourceCount { get; set; }

        // Кількість повідомлень після фільтрації
        public int TotalCount { get; set; }

        // Параметри посторінкової навігації
        public int CurrentPage { get; set; } = 1;

        public int PageSize { get; set; } = 20;

        public int TotalPages =>
            (int)Math.Ceiling((double)TotalCount / PageSize);

        public bool HasPreviousPage => CurrentPage > 1;

        public bool HasNextPage => CurrentPage < TotalPages;

        public int FirstItem =>
            TotalCount == 0
                ? 0
                : (CurrentPage - 1) * PageSize + 1;

        public int LastItem =>
            Math.Min(CurrentPage * PageSize, TotalCount);

        // Повідомлення про помилку
        public string? ErrorMessage { get; set; }
    }
}
