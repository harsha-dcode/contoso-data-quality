# Findings and recommendations

Contoso India, 2022-2025. Synthetic data. All money figures are on completed orders
(146,055 lines). Queries are in `sql/04_analysis.sql`.

## Summary

| | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|
| Revenue | ₹25.78 Cr | ₹37.71 Cr | ₹51.25 Cr | ₹62.10 Cr |
| Margin | 13.45% | 12.91% | 14.43% | 13.59% |
| Margin, without flagged lines | 12.89% | 12.30% | 13.30% | 12.95% |
| Loss on loss-making lines | ₹0.368 Cr | ₹0.594 Cr | ₹0.713 Cr | ₹0.920 Cr |
| Loss, without flagged lines | ₹0.367 Cr | ₹0.592 Cr | ₹0.709 Cr | ₹0.917 Cr |
| Revenue on loss-making lines | 18.6% | 19.1% | 17.7% | 18.5% |
| Same, without flagged lines | 18.8% | 19.3% | 18.0% | 18.7% |

Revenue grew 2.4 times. Margin did not improve with it. Over four years loss-making lines
lost ₹2.59 Cr, on 18.4% of revenue.

**Flagged lines.** 1,049 lines fail a money rule, and 979 of them are completed orders. Only 69 of them are loss-making
(of 16,161 loss lines), so removing all 979 barely moves loss: ₹2.594 Cr becomes
₹2.585 Cr. It does move the base: the share of revenue on loss-making lines goes
from 18.39% to 18.63%, and margin from 13.67% to 12.91% (Q17).

Correcting them instead (assuming quantity, price, discount and cost are right) gives the
same 12.91% margin on ₹175.30 Cr of revenue (₹1.55 Cr less than recorded), ₹2.603 Cr of loss, a 73.2% headline share, Marketplace 8.85% against
Website 14.46%, and a combined ceiling of ₹1.01 Cr (Q17). Quote overall margin as a range,
12.9% to 13.7%.

## Finding 1: most of the loss is Technology at 10-20% discount

| Discount band, all categories | Lines | Loss rate | Loss value | Share of loss |
|---|---:|---:|---:|---:|
| 0% | 517 | 0.2% | ₹0.00 Cr | 0.0% |
| 0-10% | 69,625 | 2.4% | ₹0.30 Cr | 11.6% |
| 10-20% | 54,933 | 12.7% | ₹2.08 Cr | 80.3% |
| 20-30% | 17,221 | 29.3% | ₹0.18 Cr | 7.0% |
| 30-40% | 3,759 | 64.4% | ₹0.03 Cr | 1.2% |

The simulated scenario assumed deep clearance discounts caused the loss. Deep discounts do
fail most often, but they hold little money. Inside the 10-20% band, the
**Technology** part is 10,331 lines, ₹58.80 Cr of revenue at 4.6% margin, and ₹1.90 Cr of
loss. That is 73.2% of all loss (95% bootstrap interval 71.1% to 75.3%, resampling whole
orders).

Why: the median Technology product has a 21% margin at list price. These lines carry an
average discount of 16%, which leaves very little.

The generator never discounts Technology above 20%, so this result follows partly from how
the data was made.

## Finding 2: a few products carry a large part

34 of 267 Technology products lose money overall, ₹1.16 Cr net.

| Rank | Product | Revenue (₹ lakh) | Net loss (₹ lakh) | Cumulative |
|---:|---|---:|---:|---:|
| 1 | Asus Tablet Duo 489 | 192.2 | 27.2 | 23.5% |
| 2 | Asus Tablet Pro 881 | 294.5 | 15.9 | 37.2% |
| 3 | Xiaomi Monitor Pro 858 | 160.6 | 8.1 | 44.2% |
| 4 | Xiaomi Laptop Edge 957 | 52.1 | 7.9 | 51.0% |
| 5 | Asus Laptop Edge 404 | 41.3 | 7.9 | 57.8% |
| 6 | Asus Monitor Max 897 | 102.9 | 7.0 | 63.9% |
| 7 | Asus Printer Duo 585 | 96.2 | 4.1 | 67.5% |
| 8 | Xiaomi Networking Ultra 429 | 25.2 | 3.9 | 70.8% |
| 9 | HP Monitor Prime 142 | 84.5 | 3.5 | 73.8% |
| 10 | Dell Monitor Core 888 | 466.7 | 3.4 | 76.7% |
| 11 | Samsung Tablet Pro 524 | 66.6 | 3.1 | 79.3% |
| 12 | Acer Networking Duo 556 | 28.0 | 3.0 | 82.0% |

The worst 12 lose ₹0.95 Cr net, which is 82% of the 34 products' net loss of ₹1.16 Cr.

A different measure counts only loss-making lines. On that basis the same 12 products lose
₹1.17 Cr, which is 54.6% of Technology's ₹2.14 Cr line-level loss.

## Finding 3: Marketplace earns less in every category

| Category | Marketplace | Website |
|---|---:|---:|
| Technology | 6.2% | 11.3% |
| Appliances | 6.0% | 13.5% |
| Office Supplies | 11.0% | 16.1% |
| Furniture | 22.6% | 26.9% |
| Accessories | 28.7% | 32.3% |
| **All** | **9.7%** | **15.1%** |
| All, without flagged lines | 8.9% | 14.5% |

All figures in this table cover the four years 2022-2025. Without the flagged lines,
Marketplace still trails in all five categories.

Technology is about 63% of revenue in both channels, so product mix does not explain the
gap. Commission is the likely reason, but the data does not itemise it. The generator adds
extra cost to Marketplace orders, so the gap is built in.

## Recommendations

| | R1 | R2 | R3 |
|---|---|---|---|
| Do | cap discounts at 10% on Technology products with list margin under 15% | review the 12 worst products | renegotiate commission or reprice Marketplace |
| Why | those lines lost ₹0.43 Cr net in 2025 | they hold 54.6% of Technology loss | 6.0 points below Website on ₹10.70 Cr in 2025 |
| Worth per year | ₹0.39 Cr | overlaps R1, not added | ₹0.55 Cr |
| Watch | units sold and basket value | basket value before delisting | revenue and new customers |
| Owner | Merchandising | Category manager | Channel lead |

**How the figures are worked out (Q16, 2025 only).**

- R1: re-price the 1,136 affected lines at a 10% discount, same quantity and cost. Profit
  rises by ₹0.39 Cr.
- R3: the margin gap to Website, applied to Marketplace revenue, is ₹0.64 Cr. Removing the
  lines R1 already covers leaves ₹0.55 Cr.
- Combined: ₹0.39 Cr + ₹0.55 Cr = ₹0.94 Cr. This is an illustrative ceiling: the 15%
  list-margin threshold in R1 is a chosen value, not derived.

**Without the flagged lines (2025).** The Marketplace gap is 5.82 points instead of 5.96,
and R3 after removing overlap stays at ₹0.55 Cr. R1 rises from ₹0.39 Cr to ₹0.45 Cr, so
the combined ceiling would be ₹1.00 Cr instead of ₹0.94 Cr. The lower figure is quoted.
The 46 products (Technology, list margin under 15%) are the same either way. The change in R1 comes from 7 flagged lines,
almost all from one: `ORD-2025-005156-04` records sales of ₹6.14 lakh where quantity,
price and discount give ₹0.61 lakh.

**When to reverse R1.** The lines it touches lose money today, so selling fewer of them
does not hurt by itself. The risk is losing other purchases made in the same basket, which
this data cannot measure. As an assumed trigger, not a calculated one, review the cap if
Technology units fall more than 8%.

## Illustrative targets to monitor

The targets are **illustrative**. No query or benchmark sets them.

| Metric | Now | Illustrative target |
|---|---:|---:|
| Overall margin, 2025 | 13.59% | 15% |
| Technology margin, 2025 | 9.90% | 12.5% |
| Marketplace margin, 2025 | 8.9% | 14.9% (Website's level, the full gap R3 assumes) |
| Revenue on loss-making lines, 4-year | 18.4% | under 14% |

## What this does not show

- That discounts cause lost profit beyond the arithmetic, or that units would sell at full
  price.
- Anything about real retail markets.
- Anything from the flat loss-line rate (11.0-11.1% every year), which is a generator
  artefact.
- A settled overall margin: 1,049 lines fail a money rule. Excluding the 979 completed ones
  (60% margin) moves margin from 13.67% to 12.91% and revenue on loss-making lines from
  18.4% to 18.6%. Loss value moves from ₹2.594 Cr to ₹2.585 Cr. Correcting them instead
  also gives 12.91%, but the data cannot say which value in a flagged line is wrong.

Customer repeat, Pareto, segment and cohort queries are in Q10-Q13. No recommendation
rests on them, because acquisition cost is not in the data.
