
using ContextualSearch.Data;
using ContextualSearch.Models;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using System.Net.Http.Json;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ContextualSearch.Controllers
{
    public class HomeController : Controller
    {
        private readonly ApplicationDbContext _context;

        private readonly IHttpClientFactory _httpClientFactory;

        private readonly ILogger<HomeController> _logger;

        private static readonly HashSet<string> AvailableMethods = new()
        {
            "MiniLM",
            "E5-small",
            "E5-base",
            "BGE-M3",
            "TF-IDF"
        };

        public HomeController(
            ApplicationDbContext context,
            IHttpClientFactory httpClientFactory,
            ILogger<HomeController> logger)
        {
            _context = context;
            _httpClientFactory = httpClientFactory;
            _logger = logger;
        }

        public async Task<IActionResult> Index(
            string? query,
            string searchMethod = "E5-base",
            string? source = null,
            DateTime? dateFrom = null,
            DateTime? dateTo = null,
            int topK = 10)
        {
            var model = new SearchViewModel
            {
                Query = query?.Trim() ?? string.Empty,

                SearchMethod = searchMethod,

                Source = source,

                DateFrom = dateFrom,

                DateTo = dateTo,

                TopK = Math.Clamp(topK, 1, 100)
            };

            model.AvailableSources = await _context.NewsMessages
                .AsNoTracking()
                .Select(message => message.Source)
                .Distinct()
                .OrderBy(sourceName => sourceName)
                .ToListAsync();

            if (!AvailableMethods.Contains(searchMethod))
            {
                model.ErrorMessage =
                    "Обраний метод пошуку не підтримується.";

                return View(model);
            }

            if (!ModelState.IsValid)
            {
                model.ErrorMessage =
                    "Перевірте коректність параметрів пошуку.";

                return View(model);
            }

            if (dateFrom.HasValue &&
                dateTo.HasValue &&
                dateFrom.Value.Date > dateTo.Value.Date)
            {
                model.ErrorMessage =
                    "Початкова дата не може бути пізнішою за кінцеву.";

                return View(model);
            }

            if (string.IsNullOrWhiteSpace(model.Query))
            {
                return View(model);
            }

            model.SearchPerformed = true;

            try
            {
                var filteredMessages = _context.NewsMessages
                    .AsNoTracking()
                    .AsQueryable();

                if (!string.IsNullOrWhiteSpace(source))
                {
                    filteredMessages = filteredMessages
                        .Where(message =>
                            message.Source == source);
                }

                if (dateFrom.HasValue)
                {
                    var startDate = dateFrom.Value.Date;

                    filteredMessages = filteredMessages
                        .Where(message =>
                            message.PublishedAt >= startDate);
                }

                if (dateTo.HasValue &&
                    dateTo.Value.Date < DateTime.MaxValue.Date)
                {
                    var endDate = dateTo.Value.Date.AddDays(1);

                    filteredMessages = filteredMessages
                        .Where(message =>
                            message.PublishedAt < endDate);
                }


                var allowedIds = await filteredMessages
                    .Select(message => message.Id)
                    .ToListAsync();

                model.CandidateCount = allowedIds.Count;

                if (allowedIds.Count == 0)
                {
                    return View(model);
                }

                var client = _httpClientFactory
                    .CreateClient("SearchService");

                using var response = await client.PostAsJsonAsync(
                    "search",
                    new
                    {
                        query = model.Query,

                        top_k = model.TopK,

                        method = searchMethod,

                        allowed_ids = allowedIds,

                        evaluation_mode = false
                    });

                if (!response.IsSuccessStatusCode)
                {
                    _logger.LogWarning(
                        "Search service returned status {StatusCode}",
                        response.StatusCode);

                    model.ErrorMessage =
                        "Пошуковий сервіс не зміг обробити запит.";

                    return View(model);
                }

                var searchResponse =
                    await response.Content.ReadFromJsonAsync<
                        SemanticSearchResponse>();

                if (searchResponse == null ||
                    searchResponse.Results == null)
                {
                    model.ErrorMessage =
                        "Не вдалося отримати результати пошуку.";

                    return View(model);
                }

                model.SearchTimeMs =
                    searchResponse.SearchTimeMs;

                model.SimilarityScores = searchResponse.Results
                    .GroupBy(result => result.Id)
                    .ToDictionary(
                        group => group.Key,
                        group => group.First().Similarity
                    );

                var ids = searchResponse.Results
                    .Select(result => result.Id)
                    .Distinct()
                    .ToList();

                if (ids.Count == 0)
                {
                    return View(model);
                }

                var messages = await filteredMessages
                    .Where(message => ids.Contains(message.Id))
                    .ToListAsync();

                var messagesById = messages
                    .ToDictionary(message => message.Id);

                model.Results = ids
                    .Where(id => messagesById.ContainsKey(id))
                    .Select(id => messagesById[id])
                    .ToList();
            }

            catch (HttpRequestException exception)
            {
                _logger.LogError(
                    exception,
                    "Search service connection error.");

                model.ErrorMessage =
                    "Не вдалося з'єднатися з пошуковим сервісом. " +
                    "Перевірте, чи запущено Python-сервіс.";
            }

            catch (TaskCanceledException exception)
            {
                _logger.LogWarning(
                    exception,
                    "Search service request timeout.");

                model.ErrorMessage =
                    "Перевищено час очікування відповіді " +
                    "пошукового сервісу.";
            }

            catch (JsonException exception)
            {
                _logger.LogError(
                    exception,
                    "Invalid search service JSON response.");

                model.ErrorMessage =
                    "Пошуковий сервіс повернув некоректні дані.";
            }

            return View(model);
        }

        public async Task<IActionResult> ExportDataset()
        {
            var messages = await _context.NewsMessages
                .AsNoTracking()
                .OrderBy(message => message.Id)
                .Select(message => new
                {
                    message.Id,
                    message.Text,
                    message.Source,
                    message.PublishedAt,
                    message.Category
                })
                .ToListAsync();

            return File(
                JsonSerializer.SerializeToUtf8Bytes(messages),
                "application/json",
                "news_dataset.json");
        }
    }

    public class SemanticSearchResponse
    {
        [JsonPropertyName("search_time_ms")]
        public double SearchTimeMs { get; set; }

        [JsonPropertyName("results")]
        public List<SemanticSearchResult> Results { get; set; }
            = new();
    }

    public class SemanticSearchResult
    {
        [JsonPropertyName("id")]
        public int Id { get; set; }

        [JsonPropertyName("similarity")]
        public double Similarity { get; set; }
    }
}
