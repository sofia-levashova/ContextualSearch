
using ContextualSearch.Models;
using Microsoft.EntityFrameworkCore;

namespace ContextualSearch.Data
{
    public class ApplicationDbContext : DbContext
    {
        public ApplicationDbContext(
            DbContextOptions<ApplicationDbContext> options)
            : base(options)
        {
        }

        public DbSet<NewsMessage> NewsMessages { get; set; }
            = null!;
    }
}
