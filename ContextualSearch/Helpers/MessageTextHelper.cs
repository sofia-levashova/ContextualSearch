
using System.Text.RegularExpressions;

namespace ContextualSearch.Helpers
{
    public static class MessageTextHelper
    {
        public static string CleanText(string? text)
        {
            if (string.IsNullOrWhiteSpace(text))
                return string.Empty;

            // Нормалізація перенесень рядків
            text = text.Replace("\r\n", "\n")
                       .Replace("\r", "\n");

            // Видалення службових рядків соціальних мереж
            text = Regex.Replace(
                text,
                @"(?im)^[ \t]*(?:🔗[ \t]*)?\[Сайт\]\([^\n]*$",
                "");

            text = Regex.Replace(
                text,
                @"(?im)^[ \t]*(?:🇺🇦[ \t]*)?(?:\[УС\]\([^\n]*|\[Підписатися[^\n]*)$",
                "");

            // Обробка посилань із заміненими URL
            text = Regex.Replace(
                text,
                @"\[([^\]\n]+)\]\(\[url\]\)?",
                "$1");

            // Обробка повних Markdown-посилань
            text = Regex.Replace(
                text,
                @"\[([^\]\n]+)\]\([^\)\n]*\)",
                "$1");

            // Обробка незавершених Markdown-посилань
            text = Regex.Replace(
                text,
                @"\[([^\]\n]+)\]\(",
                "$1");

            // Видалення залишків Markdown-розмітки
            text = text.Replace("**", "")
                       .Replace("__", "")
                       .Replace("[url]", "");

            // Видалення зайвих пробілів
            text = Regex.Replace(text, @"[ \t]+", " ");
            text = Regex.Replace(
                text,
                @"(?m)^[ \t]+|[ \t]+$",
                "");

            // Видалення зайвих порожніх рядків
            text = Regex.Replace(text, @"\n{3,}", "\n\n");

            return text.Trim();
        }
    }
}
