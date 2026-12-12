using Microsoft.AspNetCore.Mvc;

namespace ContextualSearch.Controllers
{
    public class AnalyticsController : Controller
    {
        public IActionResult Index()
        {
            return View();
        }
    }
}