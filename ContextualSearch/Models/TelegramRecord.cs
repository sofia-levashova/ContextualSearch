
using System.Text.Json.Serialization;

namespace ContextualSearch.Models
{
    public class TelegramRecord
    {
        [JsonPropertyName("channel")]
        public string? Channel { get; set; }

        [JsonPropertyName("post_text_redacted")]
        public string? PostText { get; set; }

        [JsonPropertyName("date")]
        public long Date { get; set; }
    }
}
