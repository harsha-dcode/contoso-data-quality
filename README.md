# Contoso India: retail data quality and profitability review

A practice project on **synthetic data**. 2022-2025, about 157,000 order lines, seven
tables. SQL Server, Python (pandas, numpy, matplotlib), Power BI.

**Scenario (simulated).** Sales come from three systems that were never reconciled: a web
platform, in-store POS and a marketplace feed. Nobody owns data quality, and finance keeps
its own numbers in Excel.

**Question.** Is revenue growth actually profitable, and where is margin leaking?

**Starting hypothesis (simulated).** Deep clearance discounts cause the loss. The data did
not support it.

## Three results

All figures are on completed orders.

| # | Result | Evidence |
|---|---|---|
| 1 | Technology lines discounted 10-20% hold **73.2%** of all loss: 10,331 lines, ₹1.90 Cr (rounded) of ₹2.59 Cr (rounded), at 4.6% margin | `04_analysis.sql` Q7b |
| 2 | 34 of 267 Technology products lose money overall. The worst 12 lose ₹0.95 Cr net, which is **82% of those 34 products' net loss**. Their loss-making lines total ₹1.17 Cr, which is 54.6% of Technology's ₹2.14 Cr line-level loss | Q5, Q16 |
| 3 | Marketplace margin is **9.7%** against Website's 15.1%, and it trails in all five categories | Q8 |

Context: revenue grew 141% (2.4 times) from 2022 to 2025 while margin stayed between 12.9%
and 14.4% (12.3% to 13.3% without the lines that fail a money rule). 18.4% of revenue sits on
loss-making lines.

**Read this before quoting results 1 and 3.** The data generator caps Technology discounts
at 20% and adds extra cost to Marketplace orders. Both patterns are built into the data.
The project shows how to find and size them, not that real retailers behave this way.

## One definition came first

The scenario's complaint is that two "total revenue" figures did not match. Both can be
right if they count different rows, so the rows are defined once:

| Basis | Includes | Lines | Revenue | Used for |
|---|---|---:|---:|---|
| Net | Completed | 146,055 | ₹176.85 Cr | revenue, profit, margin, loss |
| Placed | Completed + Returned | 152,274 | ₹185.34 Cr | return rate, demand |
| All | + Cancelled | 157,108 | ₹191.36 Cr | cancellation rate |

`sales_net` and `sales_placed` are SQL views, so the filter lives in one place.

## Recommendations

| | Action | Worth per year (2025 basis) |
|---|---|---:|
| R1 | Cap discounts at 10% on the Technology products whose list margin is under 15% (46 products) | ₹0.39 Cr |
| R2 | Review the 12 worst products: reprice, renegotiate cost or delist | overlaps R1, not added |
| R3 | Renegotiate or reprice Marketplace | ₹0.55 Cr, after removing lines R1 covers |

Combined ceiling: about **₹0.94 Cr a year**, illustrative. The 15% list-margin threshold in R1
is a chosen value, not derived. The figure assumes the same units still sell and that
Marketplace closes the whole gap. It is a ceiling, not a forecast.
Detail: [docs/findings_and_recommendations.md](docs/findings_and_recommendations.md)

## Data cleaning

Defects were counted on the raw data first (`sql/02_validation.sql`), then handled:

| Issue | Rows | Decision |
|---|---:|---|
| `ShippingDays` placeholders, 7 forms | 4,713 | null, with an `IsShippingKnown` flag |
| Dates in 5 formats: ISO, `dd/mm/yyyy`, `mm/dd/yyyy`, `dd-MMM-yyyy`, `yyyy/mm/dd` | 1,571 non-ISO | parse each format |
| Missing `PaymentMethod` | 1,571 | null |
| `Quantity = 0`, `DiscountPercent > 1` | 16 | recovered from the money columns |
| Negative-quantity credit notes | 8 | excluded |
| Duplicate dimension keys | 15 | deduplicated; the choice among 5 conflicting pairs is arbitrary |
| Orphan foreign keys | 34 | mapped to Unknown |
| Money-rule breaches | 1,049 | flagged, not corrected (700 pricing, ₹1.91 Cr gap; 349 profit, ₹0.80 lakh gap) |
| `ReturnFlag` contradicts `OrderStatus` | 12 | `OrderStatus` is trusted; no metric reads `ReturnFlag` |

The flagged rows move margins most: overall margin is 12.91% without them instead of 13.67%.
979 of the 1,049 are completed orders. Only 69 of those are loss-making, so loss value moves only from
₹2.594 Cr to ₹2.585 Cr and the 73.2% share does not change. Over the same four years, Marketplace margin is 8.9%
against Website's 14.5% without them (9.7% against 15.1% with them), and the combined ceiling is ₹1.00 Cr instead of ₹0.94 Cr. The profit-rule breaches do not flip any loss flag (Q17).
Correcting the flagged lines instead of removing them gives the same 12.91% margin and 73.2%
share, with a ceiling of ₹1.01 Cr and revenue of ₹175.30 Cr (₹1.55 Cr less than recorded).
Overall margin is therefore best quoted as a range, 12.9% to 13.7%.

## Running it

```
python provenance/01_generate_dataset.py   rebuild the raw CSVs (fixed seed)
sql/01_load_staging.sql                    load them into staging as text
sql/02_validation.sql                      count defects, change nothing
notebooks/03_cleaning.ipynb                clean, write data/clean/
sql/00_create_clean_tables.sql             typed tables from the clean CSVs
sql/04_analysis.sql                        Q1-Q17
notebooks/05_statistics.ipynb              mix effect, confounders, bootstrap
```

`data/clean/` is committed, so you can start at `00_create_clean_tables.sql`.
`sql/drills.sql` is practice, not part of the pipeline.

**Dashboard status: not built yet.** `powerbi/contoso.pbix` has a single empty report page.
The planned measures and pages are described in `powerbi/dax_measures.md` and
`powerbi/build_guide.md`.

## Limits

- **Synthetic data.** An LLM wrote a generator from my specification
  ([provenance/](provenance/)). The defect types were requested; the counts here were
  measured from the data, without using the issue manifest.
- **No cause established.** Discounted units might not have sold at full price. That needs
  a price test.
- **No basket, marketing or returns-cost data**, so a loss-making product may still be
  worth selling.
- **The loss-line rate is 11.0-11.1% in every year.** That is an artefact of generated
  data, so nothing here rests on it.

## Corrections

Two review rounds changed numbers. The first removed cancelled and returned orders from
revenue totals. The second corrected line counts attached to the wrong population, the R1
and combined sizing, and claims no query supported. See [docs/CHANGES.md](docs/CHANGES.md).
