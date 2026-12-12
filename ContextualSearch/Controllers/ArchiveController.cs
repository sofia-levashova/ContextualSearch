
using ContextualSearch.Data;
using ContextualSearch.Models;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace ContextualSearch.Controllers
{
    public class ArchiveController : Controller
    {
        private readonly ApplicationDbContext _context;

        public ArchiveController(ApplicationDbContext context)
        {
            _context = context;
        }

        public async Task<IActionResult> Index(
            string? source = null,
            DateTime? dateFrom = null,
            DateTime? dateTo = null,
            int page = 1)
        {
            var model = new ArchiveViewModel
            {
                Source = source,
                DateFrom = dateFrom,
                DateTo = dateTo,
                CurrentPage = Math.Max(1, page),
                PageSize = 20
            };

            // Отримання загальної статистики
            model.DatasetCount = await _context.NewsMessages
                .CountAsync();

            // Отримання переліку доступних джерел
            model.AvailableSources = await _context.NewsMessages
                .AsNoTracking()
                .Select(message => message.Source)
                .Distinct()
                .OrderBy(sourceName => sourceName)
                .ToListAsync();

            model.SourceCount = model.AvailableSources.Count;

            // Перевірка параметрів фільтрації
            if (!ModelState.IsValid)
            {
                model.ErrorMessage =
                    "Перевірте коректність параметрів фільтрації.";

                return View(model);
            }

            // Перевірка діапазону дат
            if (dateFrom.HasValue &&
                dateTo.HasValue &&
                dateFrom.Value.Date > dateTo.Value.Date)
            {
                model.ErrorMessage =
                    "Початкова дата не може бути пізнішою за кінцеву.";

                return View(model);
            }

            // Формування вибірки повідомлень
            var messages = _context.NewsMessages
                .AsNoTracking()
                .AsQueryable();

            // Фільтрація за джерелом
            if (!string.IsNullOrWhiteSpace(source))
            {
                messages = messages.Where(message =>
                    message.Source == source);
            }

            // Фільтрація за початковою датою
            if (dateFrom.HasValue)
            {
                var startDate = dateFrom.Value.Date;

                messages = messages.Where(message =>
                    message.PublishedAt >= startDate);
            }

            // Фільтрація за кінцевою датою
            if (dateTo.HasValue &&
                dateTo.Value.Date < DateTime.MaxValue.Date)
            {
                var endDate = dateTo.Value.Date.AddDays(1);

                messages = messages.Where(message =>
                    message.PublishedAt < endDate);
            }

            // Підрахунок повідомлень після фільтрації
            model.TotalCount = await messages.CountAsync();

            // Перевірка номера поточної сторінки
            model.CurrentPage = Math.Min(
                model.CurrentPage,
                Math.Max(1, model.TotalPages));

            // Сортування та посторінкове завантаження
            model.Messages = await messages
                .OrderByDescending(message => message.PublishedAt)
                .ThenByDescending(message => message.Id)
                .Skip((model.CurrentPage - 1) * model.PageSize)
                .Take(model.PageSize)
                .ToListAsync();

            return View(model);
        }
    }
}
