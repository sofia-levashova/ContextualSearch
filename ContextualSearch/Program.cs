
using ContextualSearch.Data;
using Microsoft.EntityFrameworkCore;

var builder = WebApplication.CreateBuilder(args);

// Підключення ASP.NET Core MVC
builder.Services.AddControllersWithViews();

// Налаштування клієнта пошукового сервісу
builder.Services.AddHttpClient("SearchService", client =>
{
    var baseUrl = builder.Configuration["SearchService:BaseUrl"]
        ?? "http://127.0.0.1:8000/";

    var timeoutSeconds = builder.Configuration
        .GetValue<int>("SearchService:TimeoutSeconds", 60);

    client.BaseAddress = new Uri(baseUrl);

    client.Timeout = TimeSpan.FromSeconds(timeoutSeconds);
});

// Підключення бази даних SQL Server
builder.Services.AddDbContext<ApplicationDbContext>(options =>
    options.UseSqlServer(
        builder.Configuration.GetConnectionString(
            "DefaultConnection")));

var app = builder.Build();

// Імпорт інформаційного набору даних
using (var scope = app.Services.CreateScope())
{
    var context = scope.ServiceProvider
        .GetRequiredService<ApplicationDbContext>();
    await context.Database.MigrateAsync();

    string datasetPath = Path.Combine(
        app.Environment.ContentRootPath,
        "Dataset",
        "news_dataset.json");

    await DatasetImporter.ImportAsync(context, datasetPath);
}

// Налаштування обробки помилок
if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Home/Error");
    app.UseHsts();
}

app.UseHttpsRedirection();

app.UseStaticFiles();

app.UseRouting();

app.UseAuthorization();

// Налаштування маршрутизації
app.MapControllerRoute(
    name: "default",
    pattern: "{controller=Home}/{action=Index}/{id?}");

app.Run();
