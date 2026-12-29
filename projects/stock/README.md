# Stock: a small inventory system

ASP.NET Core MVC, Entity Framework Core, SQLite or SQL Server. The working version behind the project guide on [Company Crush](https://sodawaitress.github.io/hungrygame/).

    cd Stock.Web && dotnet run          # opens with three sample products
    cd Stock.Tests && dotnet test       # add TEST_SQLSERVER="Server=..." to run on SQL Server

**Three rules**, all in `Stock.Web/StockService.cs`:

1. Stock never goes below zero, even when many people buy at the same moment.
2. The same order sent twice counts once.
3. Every change leaves a row in the history, and the history adds up to the count.

**Left out on purpose:** sign-in, API keys, database migrations, returns. Do not put it online as it is: anyone who can reach it can change stock.
