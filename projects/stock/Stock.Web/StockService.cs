using Microsoft.EntityFrameworkCore;

namespace Stock.Web;

public class StockException(string message) : Exception(message);

public record OrderLine(string Sku, int Quantity);
public enum OrderResult { Accepted, AlreadyReceived }

/// <summary>Every change to stock goes through here, so the rules live in one place.</summary>
public class StockService(StockDb db)
{
    public async Task<Product> AddProduct(string sku, string name, int reorderAt)
    {
        sku = sku.Trim().ToUpperInvariant();
        if (await db.Products.AnyAsync(p => p.Sku == sku)) throw new StockException($"SKU {sku} already exists.");
        var product = new Product { Sku = sku, Name = name.Trim(), ReorderAt = reorderAt };
        foreach (var id in await db.Locations.Select(l => l.Id).ToListAsync())
            db.Levels.Add(new StockLevel { Product = product, LocationId = id, OnHand = 0 });
        db.Products.Add(product);
        await db.SaveChangesAsync();
        return product;
    }

    public async Task Receive(int productId, int locationId, int quantity, string reference)
    {
        MustBePositive(quantity);
        await using var tx = await db.Database.BeginTransactionAsync();
        await Change(productId, locationId, quantity, MoveType.Receive, reference);
        await db.SaveChangesAsync();
        await tx.CommitAsync();
    }

    public async Task Transfer(int productId, int from, int to, int quantity)
    {
        MustBePositive(quantity);
        if (from == to) throw new StockException("Choose two different locations.");
        await using var tx = await db.Database.BeginTransactionAsync();
        // Always lock the lower location first, so two opposite transfers cannot block each other.
        foreach (var (location, change) in new[] { (from, -quantity), (to, quantity) }.OrderBy(x => x.Item1))
            await Change(productId, location, change, MoveType.Transfer, $"{quantity} moved");
        await db.SaveChangesAsync();
        await tx.CommitAsync();
    }

    /// <summary>All lines are taken, or none. Sending the same order again changes nothing.</summary>
    public async Task<OrderResult> TakeOrder(string channel, string number, int locationId, IReadOnlyList<OrderLine> lines)
    {
        if (lines.Count == 0) throw new StockException("An order needs at least one line.");
        foreach (var line in lines) MustBePositive(line.Quantity);
        if (await Exists(channel, number)) return OrderResult.AlreadyReceived;

        await using var tx = await db.Database.BeginTransactionAsync();
        db.Orders.Add(new SalesOrder { Channel = channel, Number = number, CreatedUtc = DateTime.UtcNow });
        try { await db.SaveChangesAsync(); }
        catch (DbUpdateException)
        {
            // Two copies arrived at the same moment. The unique index let only one of them in.
            await tx.RollbackAsync();
            db.ChangeTracker.Clear();
            if (await Exists(channel, number)) return OrderResult.AlreadyReceived;
            throw;
        }

        var skus = lines.Select(l => l.Sku.Trim().ToUpperInvariant()).Distinct().ToList();
        var products = await db.Products.AsNoTracking().Where(p => skus.Contains(p.Sku)).ToDictionaryAsync(p => p.Sku, p => p.Id);
        var unknown = skus.FirstOrDefault(s => !products.ContainsKey(s));
        if (unknown != null) throw new StockException($"Unknown SKU {unknown}.");
        foreach (var line in lines.GroupBy(l => products[l.Sku.Trim().ToUpperInvariant()]).OrderBy(g => g.Key))
            await Change(line.Key, locationId, -line.Sum(l => l.Quantity), MoveType.Sell, $"{channel} {number}");
        await db.SaveChangesAsync();
        await tx.CommitAsync();
        return OrderResult.Accepted;
    }

    // <rule>
    private async Task Change(int productId, int locationId, int change, MoveType type, string reference)
    {
        // Check and update in one SQL statement. Reading first and saving later
        // would let two buyers both see "1 left".
        var rows = await db.Levels
            .Where(l => l.ProductId == productId && l.LocationId == locationId && l.OnHand + change >= 0)
            .ExecuteUpdateAsync(s => s.SetProperty(l => l.OnHand, l => l.OnHand + change));
        if (rows == 0) throw new StockException("Not enough stock in that location.");

        db.Movements.Add(new StockMovement
        {
            ProductId = productId, LocationId = locationId, Quantity = change,
            Type = type, Reference = reference, CreatedUtc = DateTime.UtcNow
        });
    }
    // </rule>

    private Task<bool> Exists(string channel, string number) =>
        db.Orders.AnyAsync(o => o.Channel == channel && o.Number == number);

    private static void MustBePositive(int quantity)
    {
        if (quantity is < 1 or > 100_000) throw new StockException("Quantity must be between 1 and 100,000.");
    }
}
