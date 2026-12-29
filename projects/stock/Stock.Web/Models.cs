using System.ComponentModel.DataAnnotations;

namespace Stock.Web;

public class Product
{
    public int Id { get; set; }
    [Required, StringLength(40)] public string Sku { get; set; } = "";
    [Required, StringLength(120)] public string Name { get; set; } = "";
    [Range(0, 100_000), Display(Name = "Reorder at")] public int ReorderAt { get; set; }
}

public class Location
{
    public int Id { get; set; }
    [StringLength(80)] public string Name { get; set; } = "";
}

/// <summary>How many are on the shelf now. One row for each product in each location.</summary>
public class StockLevel
{
    public int ProductId { get; set; }
    public int LocationId { get; set; }
    public int OnHand { get; set; }
    public Product Product { get; set; } = null!;
    public Location Location { get; set; } = null!;
}

public enum MoveType { Receive, Sell, Transfer }

/// <summary>Why the number changed. Rows are added, never edited or deleted.</summary>
public class StockMovement
{
    public int Id { get; set; }
    public int ProductId { get; set; }
    public int LocationId { get; set; }
    public int Quantity { get; set; }
    public MoveType Type { get; set; }
    [StringLength(80)] public string Reference { get; set; } = "";
    public DateTime CreatedUtc { get; set; }
    public Location Location { get; set; } = null!;
}

/// <summary>An order from a sales channel. Channel and number together are unique.</summary>
public class SalesOrder
{
    public int Id { get; set; }
    [StringLength(40)] public string Channel { get; set; } = "";
    [StringLength(40)] public string Number { get; set; } = "";
    public DateTime CreatedUtc { get; set; }
}
