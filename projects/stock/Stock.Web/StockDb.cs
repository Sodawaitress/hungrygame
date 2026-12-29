using Microsoft.EntityFrameworkCore;

namespace Stock.Web;

public class StockDb(DbContextOptions<StockDb> options) : DbContext(options)
{
    public DbSet<Product> Products => Set<Product>();
    public DbSet<Location> Locations => Set<Location>();
    public DbSet<StockLevel> Levels => Set<StockLevel>();
    public DbSet<StockMovement> Movements => Set<StockMovement>();
    public DbSet<SalesOrder> Orders => Set<SalesOrder>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        b.Entity<Product>().HasIndex(p => p.Sku).IsUnique();
        b.Entity<SalesOrder>().HasIndex(o => new { o.Channel, o.Number }).IsUnique();
        b.Entity<StockLevel>().HasKey(l => new { l.ProductId, l.LocationId });
        // The last line of defence: even a bug in the code cannot store a negative count.
        b.Entity<StockLevel>().ToTable(t => t.HasCheckConstraint("CK_OnHand_NotNegative", "OnHand >= 0"));
        b.Entity<StockMovement>().HasOne<Product>().WithMany().HasForeignKey(m => m.ProductId);
        b.Entity<Location>().HasData(
            new Location { Id = 1, Name = "Auckland" },
            new Location { Id = 2, Name = "Christchurch" });
    }

    /// <summary>SQLite needs no setup on any computer. A SQL Server connection string switches to SQL Server.</summary>
    public static void Configure(DbContextOptionsBuilder o, string connection)
    {
        if (connection.Contains("Server=", StringComparison.OrdinalIgnoreCase)) o.UseSqlServer(connection);
        else o.UseSqlite(connection);
    }
}
