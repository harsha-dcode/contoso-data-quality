# The specification the dataset was generated from

This is the prompt, verbatim and unedited, that produced the raw CSVs this
project analyses. It was written on 1 September 2026 for Power BI PL-300
practice; this analysis reused the output afterwards.

It is here because it is the honest answer to "where did this data come from",
and because it changes how `sql/02_validation.sql` should be read. The defect
*classes* below were asked for. The counts, the columns they landed in and the
rows they hit were not, and the generator did not honour the rates it was given
-- 0.3% missing `ShippingDays` was requested and the file carries 3.00%.

---

Create a realistic synthetic Indian retail/e-commerce analytics dataset specifically designed for Microsoft Power BI PL-300 certification preparation.

The dataset must support the complete PL-300 learning lifecycle:

1. Data connectivity
2. Data profiling
3. Power Query cleaning and transformation
4. Data modeling
5. Star schema
6. Relationships
7. DAX measures
8. Time intelligence
9. Visualization
10. Advanced analytics
11. Power BI Service
12. Row-Level Security
13. Performance analysis

BUSINESS DOMAIN:
Retail / E-commerce Sales Analytics.

DATASET SIZE:
- Fact_Sales: 100,000–250,000 rows
- Dim_Customer: 5,000–10,000 rows
- Dim_Product: 1,000–2,000 rows
- Dim_Region: 50–100 rows
- Dim_Date: daily records covering 3–5 years

TABLE 1: Fact_Sales

Columns:
- OrderID: text
- OrderLineID: text, unique
- OrderDate: date
- CustomerID: text, foreign key
- ProductID: text, foreign key
- RegionID: text, foreign key
- Quantity: whole number
- UnitPrice: decimal
- DiscountPercent: decimal
- SalesAmount: decimal
- CostAmount: decimal
- ProfitAmount: decimal
- PaymentMethod: text
- SalesChannel: text
- OrderStatus: text
- ReturnFlag: boolean
- ShippingDays: whole number

Business logic:
SalesAmount should generally equal Quantity × UnitPrice × (1 - DiscountPercent).
CostAmount should generally relate to Quantity and product cost.
ProfitAmount should generally equal SalesAmount - CostAmount.
Allow legitimate negative profit.

TABLE 2: Dim_Customer

Columns:
- CustomerID: unique text primary key
- CustomerName: text
- Gender: text
- DateOfBirth: date
- Age: whole number
- AgeGroup: text
- Segment: text
- JoinDate: date
- City: text
- State: text
- RegionID: text
- CustomerStatus: text

Segments:
Consumer, Corporate, Small Business, Enterprise.

TABLE 3: Dim_Product

Columns:
- ProductID: unique text primary key
- ProductName: text
- Category: text
- SubCategory: text
- Brand: text
- LaunchDate: date
- ProductStatus: text
- StandardCost: decimal
- ListPrice: decimal

Categories:
Technology, Furniture, Office Supplies, Appliances, Accessories.

TABLE 4: Dim_Region

Columns:
- RegionID: unique text primary key
- Region: text
- Zone: text
- State: text
- City: text
- Country: text

Use realistic Indian states, cities and regional groupings.

TABLE 5: Dim_Date

Columns:
- Date
- Year
- Quarter
- QuarterNumber
- Month
- MonthNumber
- YearMonth
- WeekNumber
- Day
- DayName
- DayOfWeekNumber
- IsWeekend
- IsHoliday

Cover 3–5 complete calendar years.

DATA QUALITY ISSUES:
Deliberately introduce controlled and realistic data-quality problems.

Missing values:
- CustomerName: approximately 0.3%
- Gender: approximately 0.5%
- AgeGroup: approximately 0.3%
- JoinDate: approximately 0.3%
- City: approximately 0.2%
- State: approximately 0.2%
- Product Brand: approximately 0.5%
- Product LaunchDate: approximately 0.5%
- PaymentMethod: approximately 0.5%
- ShippingDays: approximately 0.3%

Placeholder values:
Use a small percentage of:
N/A, NA, -, Unknown, unknown, NULL, ?, and empty strings.

Text inconsistencies:
Create controlled variations such as:
Male / male / MALE / M
Female / female / FEMALE / F
Technology / technology / TECHNOLOGY
South / south / SOUTH

Include leading and trailing spaces in some text values.

Duplicate records:
Dim_Customer:
- approximately 10 duplicate rows
- some completely identical
- some with the same CustomerID but conflicting attributes

Dim_Product:
- approximately 5 duplicate ProductID records
- some identical
- some with slight attribute differences

DATE ISSUES:
Approximately 1–2% of date values should use different valid representations:
YYYY-MM-DD
DD/MM/YYYY
MM/DD/YYYY
DD-MMM-YYYY
YYYY/MM/DD

The values must remain logically recoverable and should not create random impossible dates.

NUMERIC DATA QUALITY:
Quantity:
- mostly 1–20
- include a few zero values
- include a few negative values
- include a few unusually high values

DiscountPercent:
- normally 0–40%
- include a few 50%, 100%, and invalid >100% values

ProfitAmount:
- allow legitimate negative values.

RELATIONSHIP ISSUES:
Create a small number of orphan foreign keys:
- 5–10 CustomerIDs in Fact_Sales not present in Dim_Customer
- 5–10 ProductIDs not present in Dim_Product
- 2–5 RegionIDs not present in Dim_Region

Keep the vast majority of relationships valid.

BUSINESS PATTERNS:
Data should not be completely random.

Include realistic patterns:
- Higher sales in November and December
- Technology has higher average selling prices
- Office Supplies has relatively high volume but lower margins
- Premium products have lower quantity but higher profit per unit
- Enterprise customers have fewer orders but higher average order value
- Consumer customers have more orders but lower average order value
- Some regions consistently outperform others
- Some products generate high revenue but poor profit margins

IMPORTANT:
Do not create purely random noise.
The dataset must contain realistic business relationships and controlled data-quality problems that can be discovered and resolved through Power Query.

OUTPUT:
Generate separate CSV files:
Fact_Sales.csv
Dim_Customer.csv
Dim_Product.csv
Dim_Region.csv
Dim_Date.csv
Dim_UserRegion.csv

Also generate a short data dictionary describing:
- column name
- data type
- business meaning
- primary/foreign key status
- expected relationships
- known intentional data-quality issues

The dataset must be suitable for repeated Power BI PL-300 practice.
