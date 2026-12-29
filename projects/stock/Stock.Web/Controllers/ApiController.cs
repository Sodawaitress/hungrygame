using System.ComponentModel.DataAnnotations;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;

namespace Stock.Web.Controllers;

public record OrderRequest([Required, StringLength(40)] string Channel, [Required, StringLength(40)] string Number, int LocationId, [Required] List<OrderLine> Lines);

/// <summary>What an online shop talks to.</summary>
[ApiController, Route("api")]
public class ApiController(StockDb db, StockService stock) : ControllerBase
{
    [HttpGet("stock/{sku}")]
    public async Task<IActionResult> Stock(string sku)
    {
        var levels = await db.Levels.AsNoTracking().Where(l => l.Product.Sku == sku.ToUpper())
            .Select(l => new { l.LocationId, location = l.Location.Name, l.OnHand }).ToListAsync();
        return levels.Count == 0 ? NotFound() : Ok(new { sku = sku.ToUpperInvariant(), total = levels.Sum(l => l.OnHand), levels });
    }

    [HttpPost("orders")]
    public async Task<IActionResult> Order(OrderRequest order)
    {
        try
        {
            return await stock.TakeOrder(order.Channel, order.Number, order.LocationId, order.Lines) == OrderResult.Accepted
                ? StatusCode(201, new { status = "accepted" })
                : Ok(new { status = "already received" });
        }
        catch (StockException e) { return Conflict(new { error = e.Message }); }
    }
}
