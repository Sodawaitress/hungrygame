using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace Stock.Web.Controllers;

public record StockRow(Product Product, int OnHand) { public bool Low => OnHand <= Product.ReorderAt; }
public record ProductPage(Product Product, List<StockLevel> Levels, List<StockMovement> History);

[AutoValidateAntiforgeryToken]
public class ProductsController(StockDb db, StockService stock) : Controller
{
    public async Task<IActionResult> Index(string? q)
    {
        var products = db.Products.AsNoTracking();
        if (!string.IsNullOrWhiteSpace(q)) products = products.Where(p => p.Sku.Contains(q) || p.Name.Contains(q));
        ViewData["q"] = q;
        // One query for the whole page: the database does the adding up.
        return View(await products.OrderBy(p => p.Sku)
            .Select(p => new StockRow(p, db.Levels.Where(l => l.ProductId == p.Id).Sum(l => l.OnHand))).ToListAsync());
    }

    public async Task<IActionResult> Details(int id)
    {
        var product = await db.Products.AsNoTracking().FirstOrDefaultAsync(p => p.Id == id);
        if (product == null) return NotFound();
        return View(new ProductPage(product,
            await db.Levels.AsNoTracking().Include(l => l.Location).Where(l => l.ProductId == id).OrderBy(l => l.LocationId).ToListAsync(),
            await db.Movements.AsNoTracking().Include(m => m.Location).Where(m => m.ProductId == id).OrderByDescending(m => m.Id).Take(50).ToListAsync()));
    }

    public IActionResult Create() => View(new Product());

    [HttpPost]
    public async Task<IActionResult> Create([Bind("Sku,Name,ReorderAt")] Product input)
    {
        if (!ModelState.IsValid) return View(input);
        try { return RedirectToAction(nameof(Details), new { id = (await stock.AddProduct(input.Sku, input.Name, input.ReorderAt)).Id }); }
        catch (StockException e) { ModelState.AddModelError(nameof(input.Sku), e.Message); return View(input); }
    }

    [HttpPost]
    public Task<IActionResult> Receive(int id, int locationId, int quantity, string? reference) =>
        Try(id, () => stock.Receive(id, locationId, quantity, reference ?? ""));

    [HttpPost]
    public Task<IActionResult> Transfer(int id, int from, int to, int quantity) =>
        Try(id, () => stock.Transfer(id, from, to, quantity));

    private async Task<IActionResult> Try(int id, Func<Task> work)
    {
        try { await work(); }
        catch (StockException e) { TempData["error"] = e.Message; }
        return RedirectToAction(nameof(Details), new { id });
    }
}
