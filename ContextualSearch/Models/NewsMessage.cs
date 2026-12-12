
namespace ContextualSearch.Models
{
    public class NewsMessage
    {
        public int Id { get; set; }

        public string Text { get; set; } = string.Empty;

        public string Source { get; set; } = string.Empty;

        public DateTime PublishedAt { get; set; }

        public string Category { get; set; } = string.Empty;
    }
}
