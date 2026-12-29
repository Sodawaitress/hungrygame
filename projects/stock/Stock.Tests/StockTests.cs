using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.EntityFrameworkCore;
using Stock.Web;
using Xunit;

namespace Stock.Tests;

/// <summary>Each test gets its own empty database. Set TEST_SQLSERVER to run the same tests on SQL Server.</summary>
public class StockTests : IDisposable
{
    private readonly string name = "stock_" + Guid.NewGuid().ToString("N");
    private readonly string connection;

    public StockTests()
    {
        var server = Environment.GetEnvironmentVariable("TEST_SQLSERVER");
        connection = string.IsNullOrEmpty(server) ? $"Data Source={Path.Combine(Path.GetTempPath(), name)}.db" : $"{server};Database={name}";
        using var db = Open();
        db.Database.EnsureCreated();
    }

    public void Dispose() { using var db = Open(); db.Database.EnsureDeleted(); }

    private StockDb Open()
    {
        var o = new DbContextOptionsBuilder<StockDb>();
        StockDb.Configure(o, connection);
        return new StockDb(o.Options);
    }

    private async Task<int> ProductWith(int onHand, string sku = "MUG")
    {
        await using var db = Open();
        var service = new StockService(db);
        var p = await service.AddProduct(sku, "Mug", 5);
        if (onHand > 0) await service.Receive(p.Id, 1, onHand, "test");
        return p.Id;
    }

    private async Task<int> OnHand(int product, int location = 1)
    {
        await using var db = Open();
        return await db.Levels.Where(l => l.ProductId == product && l.LocationId == location).Select(l => l.OnHand).SingleAsync();
    }

    private async Task<OrderResult> Order(string number, params OrderLine[] lines)
    {
        await using var db = Open();
        return await new StockService(db).TakeOrder("Shop", number, 1, lines);
    }

    [Fact]
    public async Task Twenty_buyers_and_five_mugs_means_five_sales()
    {
        var mug = await ProductWith(5);
        var sold = await Task.WhenAll(Enumerable.Range(1, 20).Select(i => Task.Run(async () =>
        {
            try { return await Order("A" + i, new OrderLine("MUG", 1)) == OrderResult.Accepted; }
            catch (StockException) { return false; }
        })));
        Assert.Equal(5, sold.Count(x => x));
        Assert.Equal(0, await OnHand(mug));
    }

    [Fact]
    public async Task The_same_order_sent_twice_counts_once()
    {
        var mug = await ProductWith(5);
        Assert.Equal(OrderResult.Accepted, await Order("A1", new OrderLine("MUG", 2)));
        Assert.Equal(OrderResult.AlreadyReceived, await Order("A1", new OrderLine("MUG", 2)));
        Assert.Equal(3, await OnHand(mug));
    }

    [Fact]
    public async Task The_same_order_sent_many_times_at_once_counts_once()
    {
        var mug = await ProductWith(5);
        var results = await Task.WhenAll(Enumerable.Range(1, 8).Select(_ => Task.Run(() => Order("A1", new OrderLine("MUG", 1)))));
        Assert.Single(results, OrderResult.Accepted);
        Assert.Equal(4, await OnHand(mug));
    }

    [Fact]
    public async Task If_one_line_is_out_of_stock_nothing_is_taken()
    {
        var mug = await ProductWith(5);
        await ProductWith(0, "TEE");
        await Assert.ThrowsAsync<StockException>(() => Order("A1", new OrderLine("MUG", 1), new OrderLine("TEE", 1)));
        Assert.Equal(5, await OnHand(mug));
        await using var db = Open();
        Assert.Empty(await db.Orders.ToListAsync());
    }

    [Fact]
    public async Task A_transfer_moves_stock_and_the_total_stays_the_same()
    {
        var mug = await ProductWith(5);
        await using var db = Open();
        await new StockService(db).Transfer(mug, 1, 2, 3);
        Assert.Equal(2, await OnHand(mug, 1));
        Assert.Equal(3, await OnHand(mug, 2));
    }

    [Fact]
    public async Task The_history_always_adds_up_to_the_count()
    {
        var mug = await ProductWith(10);
        await Order("A1", new OrderLine("MUG", 4));
        await using var db = Open();
        await new StockService(db).Transfer(mug, 1, 2, 2);
        foreach (var location in new[] { 1, 2 })
            Assert.Equal(await OnHand(mug, location), await db.Movements.Where(m => m.ProductId == mug && m.LocationId == location).SumAsync(m => m.Quantity));
    }

    [Fact]
    public async Task The_pages_and_the_api_work_together()
    {
        using var app = new WebApplicationFactory<Program>().WithWebHostBuilder(b => b.UseSetting("ConnectionStrings:Stock", connection));
        var client = app.CreateClient();
        Assert.Contains("Enamel mug", await client.GetStringAsync("/"));
        Assert.Contains("Opening stock", await client.GetStringAsync("/Products/Details/1"));
        Assert.Contains("Reorder at", await client.GetStringAsync("/Products/Create"));

        object Request(string number, int quantity) => new { channel = "Shop", number, locationId = 1, lines = new[] { new { sku = "mug-01", quantity } } };
        Assert.Equal(HttpStatusCode.Created, (await client.PostAsJsonAsync("/api/orders", Request("B1", 8))).StatusCode);
        Assert.Equal(HttpStatusCode.OK, (await client.PostAsJsonAsync("/api/orders", Request("B1", 8))).StatusCode);
        Assert.Equal(HttpStatusCode.Conflict, (await client.PostAsJsonAsync("/api/orders", Request("B2", 999))).StatusCode);
        Assert.Equal(HttpStatusCode.BadRequest, (await client.PostAsJsonAsync("/api/orders", new { channel = "Shop" })).StatusCode);
        Assert.Contains("\"total\":52", await client.GetStringAsync("/api/stock/mug-01"));
    }
}
