
using System;
using System.Collections.Generic;

namespace ContextualSearch.Models
{
    public class SearchViewModel
    {
        public string Query { get; set; } = string.Empty;

        public string SearchMethod { get; set; } = "E5-base";

        // Параметри фільтрації
        public string? Source { get; set; }

        public DateTime? DateFrom { get; set; }

        public DateTime? DateTo { get; set; }

        // Кількість результатів пошуку
        public int TopK { get; set; } = 10;

        // Список доступних джерел
        public List<string> AvailableSources { get; set; } = new();

        // Результати пошуку
        public List<NewsMessage> Results { get; set; } = new();

        // Коефіцієнти косинусної близькості
        public Dictionary<int, double> SimilarityScores { get; set; } = new();

        // Час виконання пошуку
        public double SearchTimeMs { get; set; }

        // Кількість повідомлень після фільтрації
        public int CandidateCount { get; set; }

        // Ознака виконаного пошуку
        public bool SearchPerformed { get; set; }

        // Повідомлення про помилку
        public string? ErrorMessage { get; set; }

        public int TotalCount => Results.Count;
    }
}
