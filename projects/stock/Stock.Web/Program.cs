using Microsoft.EntityFrameworkCore;
using Stock.Web;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddControllersWithViews();
builder.Services.AddDbContext<StockDb>((services, o) => StockDb.Configure(o,
    services.GetRequiredService<IConfiguration>().GetConnectionString("Stock") ?? "Data Source=stock.db"));
builder.Services.AddScoped<StockService>();

var app = builder.Build();
using (var scope = app.Services.CreateScope())
{
    var db = scope.ServiceProvider.GetRequiredService<StockDb>();
    db.Database.EnsureCreated();
    if (!db.Products.Any())
    {
        var stock = scope.ServiceProvider.GetRequiredService<StockService>();
        foreach (var (sku, name, reorder, auckland, christchurch) in new[]
                 { ("MUG-01", "Enamel mug", 20, 48, 12), ("TEE-M", "T-shirt, medium", 15, 9, 3), ("BAG-02", "Canvas bag", 10, 30, 0) })
        {
            var p = await stock.AddProduct(sku, name, reorder);
            await stock.Receive(p.Id, 1, auckland, "Opening stock");
            if (christchurch > 0) await stock.Receive(p.Id, 2, christchurch, "Opening stock");
        }
    }
}

app.UseStaticFiles();
app.MapControllerRoute("default", "{controller=Products}/{action=Index}/{id?}");
app.Run();
