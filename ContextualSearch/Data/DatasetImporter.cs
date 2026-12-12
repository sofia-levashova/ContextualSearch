using ContextualSearch.Models;
using Microsoft.EntityFrameworkCore;
using System.Text.Json;

namespace ContextualSearch.Data
{
    public static class DatasetImporter
    {
        public static async Task ImportAsync(
            ApplicationDbContext context,
            string filePath)
        {
            if (await context.NewsMessages.AnyAsync())
            {
                Console.WriteLine(
                    "База вже містить повідомлення. Імпорт пропущено.");
                return;
            }

            if (!File.Exists(filePath))
            {
                throw new FileNotFoundException(
                    "Файл датасету не знайдено.", filePath);
            }

            using var stream = File.OpenRead(filePath);

            var messages =
                await JsonSerializer.DeserializeAsync<List<NewsMessage>>(
                    stream);

            if (messages == null || messages.Count == 0)
            {
                throw new InvalidDataException(
                    "Датасет порожній або має некоректний формат.");
            }

            if (messages.Any(m => m.Id <= 0) ||
                messages.Select(m => m.Id).Distinct().Count()
                    != messages.Count)
            {
                throw new InvalidDataException(
                    "Датасет містить некоректні або повторювані ID.");
            }

            await using var transaction =
                await context.Database.BeginTransactionAsync();

            try
            {
                await context.Database.ExecuteSqlRawAsync(
                    "SET IDENTITY_INSERT [dbo].[NewsMessages] ON");

                context.NewsMessages.AddRange(messages);

                await context.SaveChangesAsync();

                await context.Database.ExecuteSqlRawAsync(
                    "SET IDENTITY_INSERT [dbo].[NewsMessages] OFF");

                await transaction.CommitAsync();

                Console.WriteLine(
                    $"Імпорт завершено. Додано: {messages.Count} повідомлень.");
            }
            catch
            {
                await transaction.RollbackAsync();
                throw;
            }
        }
    }
}