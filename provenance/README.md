# Provenance

Where the raw data came from, and everything needed to rebuild it.

| File | What it is |
|---|---|
| `dataset_prompt.md` | The specification the dataset was generated from, verbatim |
| `01_generate_dataset.py` | The generator. `SEED = 300300`, so it reproduces the CSVs exactly |
| `Issue_Manifest.csv` | Every injected defect: row identifier, expected value, actual value, severity, reason, intended resolution |
| `Data_Dictionary.xlsx` | Column types, keys and business meaning |

## Rebuilding the raw files

```
pip install numpy pandas openpyxl
python provenance/01_generate_dataset.py
```

The seed is fixed, so the output is the same input this project ran on. That
makes `sql/01_load_staging.sql` runnable, which it isn't otherwise, because the
raw CSVs are not committed.

## What the manifest says was injected

| Issue type | Rows |
|---|---:|
| Text inconsistency | 3,403 |
| Missing value | 3,280 |
| Placeholder value | 3,142 |
| Mixed date format | 1,571 |
| Business rule violation | 1,067 |
| Whitespace | 290 |
| Orphan foreign key | 34 |
| Invalid value | 29 |
| Duplicate key, identical | 10 |
| Duplicate key, conflicting | 5 |
| **Total** | **12,831** |

## Publishing the answer key

The manifest is an answer key, and publishing it invites the obvious question:
did the validation step find these defects or read them off this file?

It read nothing off this file, and the repository already contained the evidence
before this folder existed. The README records that my first pass at the
`ShippingDays` placeholders listed three junk values I had noticed by eye and
found 2,213 rows; asking the data which values would not cast to a number found
seven forms and 4,713 rows. With the manifest open, the first number would have
been the second one.

What the manifest does establish is that the counts reconcile. It records 1,571
mixed date formats, 34 orphan foreign keys and 15 duplicate dimension keys.
`sql/02_validation.sql` reports 1,571 non-ISO `OrderDate` values, 15 + 15 + 4
orphans across customer, product and region, and 10 + 5 duplicate keys across
`Dim_Customer` and `Dim_Product`. Same three totals, arrived at from the data.

## What was specified and what was not

The specification named defect classes and target rates. It did not say which
rows they would land in, and the generator did not hit the rates it was given:

| | Asked for | Delivered |
|---|---|---|
| Missing `ShippingDays` | 0.3% | 3.00%, 4,713 rows — ten times |
| Missing `PaymentMethod` | 0.5% | 1.00%, 1,571 rows — twice |

So the counts in the validation step are measured, not recited. Knowing that a
column would contain placeholders is not the same as knowing there were seven
forms of them across 4,713 rows, which is the part that took the work.
