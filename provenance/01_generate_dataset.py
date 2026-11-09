"""
01_generate_dataset.py  --  PL-300 training dataset, v2
===================================================================
Indian retail / e-commerce sales analytics star schema.

Design principle: messy enough to require Power Query, clean enough
that a competent analyst can logically fix every problem. Every
intentional defect is recorded in Issue_Manifest.xlsx with the row
identifier, the expected value and the expected cleaning action.

Outputs (data/):
    Fact_Sales.csv  Dim_Customer.csv  Dim_Product.csv
    Dim_Region.csv  Dim_Date.csv      Dim_UserRegion.csv
    Dim_Channel.csv
Outputs (docs/):
    Data_Dictionary.xlsx   Issue_Manifest.xlsx

Deterministic: fixed SEED reproduces the dataset exactly.
"""

import numpy as np
import pandas as pd
from datetime import date
from pathlib import Path

SEED = 300300
rng = np.random.default_rng(SEED)

ROOT = Path(r"C:\Users\koush\pl300-retail-dataset")
OUT = ROOT / "data"
DOCS = ROOT / "docs"
OUT.mkdir(parents=True, exist_ok=True)
DOCS.mkdir(parents=True, exist_ok=True)

START = date(2022, 1, 1)
END = date(2025, 12, 31)
WINDOW = (END - START).days

N_CUSTOMERS = 8000
N_PRODUCTS = 1400
N_ORDERS = 74000            # -> ~170k order lines

# ===================================================================
# ISSUE MANIFEST
# ===================================================================
ISSUES = []


def log(table, column, issue, ident, expected, actual, severity, reason, resolution):
    ISSUES.append({
        "Table": table, "Column": column, "IssueType": issue,
        "AffectedRowIdentifier": ident, "ExpectedValue": expected,
        "ActualValue": actual, "Severity": severity, "Reason": reason,
        "ExpectedResolution": resolution,
    })


# ===================================================================
# 1. DIM_REGION  (Country > Zone > Region > State > City)   -- CLEAN
# ===================================================================
# 10 sales regions so that the intended revenue split is arithmetically
# reachable: one region at ~22%, mid regions 8-15%, tail regions 3-7%.

GEO = {
    "Mumbai Metro": ("West", 0.22, [
        ("Mumbai", "Maharashtra"), ("Thane", "Maharashtra"),
        ("Navi Mumbai", "Maharashtra"), ("Kalyan", "Maharashtra")]),
    "Delhi NCR": ("North", 0.15, [
        ("New Delhi", "Delhi"), ("Gurugram", "Haryana"), ("Noida", "Uttar Pradesh"),
        ("Faridabad", "Haryana"), ("Ghaziabad", "Uttar Pradesh"), ("Sonipat", "Haryana")]),
    "Bengaluru & Karnataka": ("South", 0.125, [
        ("Bengaluru", "Karnataka"), ("Mysuru", "Karnataka"), ("Mangaluru", "Karnataka"),
        ("Hubballi", "Karnataka"), ("Belagavi", "Karnataka")]),
    "Gujarat & Maharashtra": ("West", 0.11, [
        ("Pune", "Maharashtra"), ("Ahmedabad", "Gujarat"), ("Surat", "Gujarat"),
        ("Nagpur", "Maharashtra"), ("Vadodara", "Gujarat"), ("Nashik", "Maharashtra"),
        ("Rajkot", "Gujarat"), ("Aurangabad", "Maharashtra"), ("Bhavnagar", "Gujarat"),
        ("Kolhapur", "Maharashtra"), ("Panaji", "Goa"), ("Margao", "Goa")]),
    "Tamil Nadu & Kerala": ("South", 0.10, [
        ("Chennai", "Tamil Nadu"), ("Coimbatore", "Tamil Nadu"), ("Kochi", "Kerala"),
        ("Madurai", "Tamil Nadu"), ("Thiruvananthapuram", "Kerala"),
        ("Tiruchirappalli", "Tamil Nadu"), ("Kozhikode", "Kerala"),
        ("Salem", "Tamil Nadu"), ("Thrissur", "Kerala")]),
    "North Plains": ("North", 0.09, [
        ("Lucknow", "Uttar Pradesh"), ("Jaipur", "Rajasthan"), ("Kanpur", "Uttar Pradesh"),
        ("Ludhiana", "Punjab"), ("Agra", "Uttar Pradesh"), ("Varanasi", "Uttar Pradesh"),
        ("Meerut", "Uttar Pradesh"), ("Amritsar", "Punjab"), ("Jodhpur", "Rajasthan"),
        ("Chandigarh", "Chandigarh"), ("Jalandhar", "Punjab"), ("Kota", "Rajasthan"),
        ("Dehradun", "Uttarakhand"), ("Udaipur", "Rajasthan"), ("Panipat", "Haryana"),
        ("Ambala", "Haryana"), ("Haridwar", "Uttarakhand"), ("Jammu", "Jammu & Kashmir"),
        ("Srinagar", "Jammu & Kashmir"), ("Shimla", "Himachal Pradesh")]),
    "Telangana & Andhra": ("South", 0.07, [
        ("Hyderabad", "Telangana"), ("Visakhapatnam", "Andhra Pradesh"),
        ("Vijayawada", "Andhra Pradesh"), ("Warangal", "Telangana"),
        ("Guntur", "Andhra Pradesh"), ("Nellore", "Andhra Pradesh")]),
    "Kolkata & West Bengal": ("East", 0.06, [
        ("Kolkata", "West Bengal"), ("Howrah", "West Bengal"),
        ("Siliguri", "West Bengal"), ("Durgapur", "West Bengal"),
        ("Asansol", "West Bengal")]),
    "Central India": ("Central", 0.038, [
        ("Indore", "Madhya Pradesh"), ("Bhopal", "Madhya Pradesh"),
        ("Raipur", "Chhattisgarh"), ("Jabalpur", "Madhya Pradesh"),
        ("Gwalior", "Madhya Pradesh"), ("Prayagraj", "Uttar Pradesh"),
        ("Ujjain", "Madhya Pradesh"), ("Bhilai", "Chhattisgarh"),
        ("Bilaspur", "Chhattisgarh"), ("Jhansi", "Uttar Pradesh"),
        ("Sagar", "Madhya Pradesh")]),
    "East Interior": ("East", 0.038, [
        ("Patna", "Bihar"), ("Bhubaneswar", "Odisha"), ("Ranchi", "Jharkhand"),
        ("Guwahati", "Assam"), ("Jamshedpur", "Jharkhand"), ("Cuttack", "Odisha"),
        ("Rourkela", "Odisha"), ("Gaya", "Bihar"), ("Dibrugarh", "Assam"),
        ("Shillong", "Meghalaya"), ("Agartala", "Tripura"), ("Imphal", "Manipur")]),
}

rows, share = [], []
for region, (zone, tgt, cities) in GEO.items():
    # Within a region the first-listed city is the largest; weight decays.
    w = np.array([1.0 / (i + 1) ** 0.55 for i in range(len(cities))])
    w = w / w.sum()
    for (city, state), wi in zip(cities, w):
        rows.append((region, zone, state, city))
        share.append(tgt * wi)

dim_region = pd.DataFrame(rows, columns=["Region", "Zone", "State", "City"])
dim_region.insert(0, "RegionID", [f"R{i:03d}" for i in range(1, len(dim_region) + 1)])
dim_region["Country"] = "India"
dim_region = dim_region[["RegionID", "Region", "Zone", "State", "City", "Country"]]
N_REGIONS = len(dim_region)

reg_p = np.array(share)
reg_p = reg_p / reg_p.sum()

# Mild basket-value tilt only, so revenue share tracks the intended split.
reg_value_mult = rng.uniform(0.94, 1.08, N_REGIONS)

ZONE_SHIP = {"North": 0, "West": 0, "South": 0, "Central": 1, "East": 1}
zone_ship_add = dim_region["Zone"].map(ZONE_SHIP).to_numpy()


# ===================================================================
# 2. DIM_DATE  -- 100% CLEAN
# ===================================================================
dates = pd.date_range(START, END, freq="D")
dim_date = pd.DataFrame({"Date": dates})
dim_date["Year"] = dim_date["Date"].dt.year
dim_date["QuarterNumber"] = dim_date["Date"].dt.quarter
dim_date["Quarter"] = "Q" + dim_date["QuarterNumber"].astype(str)
dim_date["MonthNumber"] = dim_date["Date"].dt.month
dim_date["Month"] = dim_date["Date"].dt.strftime("%B")
dim_date["YearMonth"] = dim_date["Date"].dt.strftime("%Y-%m")
dim_date["WeekNumber"] = dim_date["Date"].dt.isocalendar().week.astype(int)
dim_date["Day"] = dim_date["Date"].dt.day
dim_date["DayName"] = dim_date["Date"].dt.strftime("%A")
dim_date["DayOfWeekNumber"] = dim_date["Date"].dt.dayofweek + 1     # 1 = Monday
dim_date["IsWeekend"] = dim_date["DayOfWeekNumber"].isin([6, 7])

FIXED_HOLIDAYS = {(1, 1), (1, 26), (8, 15), (10, 2), (12, 25)}
FLOATING = [
    "2022-10-24", "2023-11-12", "2024-10-31", "2025-10-20",   # Diwali
    "2022-03-18", "2023-03-08", "2024-03-25", "2025-03-14",   # Holi
    "2022-10-05", "2023-10-24", "2024-10-12", "2025-10-02",   # Dussehra
    "2022-05-03", "2023-04-22", "2024-04-11", "2025-03-31",   # Eid al-Fitr
    "2022-04-15", "2023-04-07", "2024-03-29", "2025-04-18",   # Good Friday
    "2022-08-11", "2023-08-30", "2024-08-19", "2025-08-09",   # Raksha Bandhan
]
float_hol = pd.to_datetime(FLOATING)
is_fixed = pd.Series(
    [(m, d) in FIXED_HOLIDAYS for m, d in zip(dim_date["MonthNumber"], dim_date["Day"])])
dim_date["IsHoliday"] = (is_fixed | dim_date["Date"].isin(float_hol)).to_numpy()

dim_date = dim_date[[
    "Date", "Year", "Quarter", "QuarterNumber", "Month", "MonthNumber", "YearMonth",
    "WeekNumber", "Day", "DayName", "DayOfWeekNumber", "IsWeekend", "IsHoliday"]]

# --- Daily order-volume weights ------------------------------------
# Nov and Dec must land ~20-30% above the average month, so the seasonal
# curve is deliberately gentle and the festive spike is short and modest.
MONTH_SEASONALITY = np.array([
    0.92, 0.88, 0.96, 0.94, 0.97, 0.93,    # Jan - Jun
    0.95, 0.98, 1.02, 1.10, 1.28, 1.24,    # Jul - Dec
])
YEAR_GROWTH = {2022: 1.00, 2023: 1.15, 2024: 1.32, 2025: 1.50}
DOW_SHAPE = np.array([0.99, 0.97, 0.98, 1.01, 1.10, 1.14, 0.95])   # Mon..Sun

dd = dim_date["Date"]
w = (MONTH_SEASONALITY[dd.dt.month.to_numpy() - 1]
     * dd.dt.year.map(YEAR_GROWTH).to_numpy()
     * DOW_SHAPE[dd.dt.dayofweek.to_numpy()])

for h in float_hol[:4]:                       # short pre-Diwali surge
    win = (dd >= h - pd.Timedelta(days=6)) & (dd <= h)
    w = np.where(win.to_numpy(), w * 1.30, w)

w = w * rng.uniform(0.95, 1.05, size=len(w))
day_p = w / w.sum()
day_values = dd.to_numpy()
cum_p = np.cumsum(day_p)


# ===================================================================
# 3. DIM_CHANNEL  -- CLEAN
# ===================================================================
dim_channel = pd.DataFrame({
    "ChannelID": ["CH01", "CH02", "CH03", "CH04"],
    "Channel": ["Website", "Mobile App", "Retail Store", "Marketplace"],
    "ChannelType": ["Online", "Online", "Offline", "Online"],
})
CH_IDS = dim_channel["ChannelID"].tolist()


# ===================================================================
# 4. DIM_PRODUCT
# ===================================================================
CATS = {
    "Technology": {
        "w": 0.20, "margin": 0.21, "pop": 0.85, "qty_lam": 0.5, "dcap": 0.20,
        "subs": ["Laptops", "Smartphones", "Monitors", "Printers", "Networking", "Tablets"],
        "brands": ["HP", "Dell", "Lenovo", "Asus", "Acer", "Samsung", "Xiaomi"],
        "mu": 10.30, "sig": 0.70, "lo": 4000, "hi": 165000,
    },
    "Furniture": {
        "w": 0.15, "margin": 0.34, "pop": 0.50, "qty_lam": 0.8, "dcap": 0.30,
        "subs": ["Office Chairs", "Desks", "Storage Units", "Sofas", "Beds"],
        "brands": ["Godrej Interio", "Nilkamal", "Durian", "Wakefit", "Featherlite"],
        "mu": 9.25, "sig": 0.65, "lo": 1500, "hi": 70000,
    },
    "Office Supplies": {
        "w": 0.31, "margin": 0.24, "pop": 2.7, "qty_lam": 4.5, "dcap": 0.40,
        "subs": ["Paper", "Binders", "Pens & Art", "Envelopes", "Labels", "Filing"],
        "brands": ["Camlin", "Classmate", "JK Paper", "Faber-Castell", "Solo", "Navneet"],
        "mu": 5.05, "sig": 0.60, "lo": 20, "hi": 2200,
    },
    "Appliances": {
        "w": 0.14, "margin": 0.24, "pop": 0.55, "qty_lam": 0.35, "dcap": 0.22,
        "subs": ["Refrigerators", "Washing Machines", "Microwaves", "Air Conditioners", "Fans"],
        "brands": ["Voltas", "Godrej", "Whirlpool", "Havells", "LG", "Blue Star", "Bajaj"],
        "mu": 9.90, "sig": 0.62, "lo": 2000, "hi": 110000,
    },
    "Accessories": {
        "w": 0.20, "margin": 0.40, "pop": 1.5, "qty_lam": 2.0, "dcap": 0.40,
        "subs": ["Keyboards", "Mice", "Cables", "Laptop Bags", "Chargers", "Headphones"],
        "brands": ["Logitech", "boAt", "Zebronics", "Portronics", "Amkette", "HP"],
        "mu": 6.85, "sig": 0.68, "lo": 150, "hi": 11000,
    },
}
cat_names = list(CATS)
cat_probs = np.array([CATS[c]["w"] for c in cat_names])
cat_probs = cat_probs / cat_probs.sum()

p_cat = rng.choice(cat_names, size=N_PRODUCTS, p=cat_probs)
p_sub, p_brand, p_price, p_margin = [], [], [], []
for c in p_cat:
    cfg = CATS[c]
    p_sub.append(cfg["subs"][rng.integers(len(cfg["subs"]))])
    p_brand.append(cfg["brands"][rng.integers(len(cfg["brands"]))])
    p_price.append(float(np.clip(rng.lognormal(cfg["mu"], cfg["sig"]), cfg["lo"], cfg["hi"])))
    p_margin.append(float(np.clip(rng.normal(cfg["margin"], 0.05), 0.03, 0.60)))

p_price = np.maximum(np.round(np.array(p_price), 0) - 0.01, 9.99)
p_margin = np.array(p_margin)

MODELS = ["Pro", "Max", "Lite", "Plus", "Air", "Ultra", "Core", "Neo",
          "Prime", "Edge", "Nova", "Slim", "Duo", "Elite", "Go"]


def singular(s):
    return s[:-1] if s.endswith("s") and not s.endswith("ss") else s


p_name = [f"{b} {singular(s)} {MODELS[rng.integers(len(MODELS))]} {rng.integers(100, 999)}"
          for b, s in zip(p_brand, p_sub)]

dim_product = pd.DataFrame({
    "ProductID": [f"P{i:05d}" for i in range(1, N_PRODUCTS + 1)],
    "ProductName": p_name, "Category": p_cat, "SubCategory": p_sub,
    "Brand": p_brand, "ListPrice": p_price,
})

# Premium tier = top 15% by price within its own category
prem = np.zeros(N_PRODUCTS, dtype=bool)
for c in cat_names:
    m = (dim_product["Category"] == c).to_numpy()
    prem |= m & (p_price >= np.quantile(p_price[m], 0.85))
dim_product["_IsPremium"] = prem

# 40 popular but barely profitable SKUs: high revenue, poor margin.
pool = np.flatnonzero(dim_product["Category"].isin(["Technology", "Appliances"]).to_numpy() & ~prem)
trap_idx = rng.choice(pool, size=40, replace=False)
p_margin[trap_idx] = rng.uniform(0.04, 0.09, size=len(trap_idx))
dim_product["_MarginRate"] = p_margin
dim_product["StandardCost"] = np.round(p_price * (1 - p_margin), 2)

legacy = rng.random(N_PRODUCTS) < 0.35
launch_off = np.where(legacy, -rng.integers(30, 1400, N_PRODUCTS),
                      rng.integers(0, int(WINDOW * 0.85), N_PRODUCTS))
dim_product["LaunchDate"] = pd.to_datetime(START) + pd.to_timedelta(launch_off, unit="D")

sr = rng.random(N_PRODUCTS)
dim_product["ProductStatus"] = np.select(
    [sr < 0.78, sr < 0.92], ["Active", "Discontinued"], default="Clearance")
recent = dim_product["LaunchDate"] > (pd.to_datetime(END) - pd.Timedelta(days=180))
dim_product.loc[recent, "ProductStatus"] = "New"

pop = np.array([CATS[c]["pop"] for c in p_cat]) * (rng.pareto(1.7, N_PRODUCTS) + 0.25)
pop *= np.where(prem, 0.38, 1.0)
st = dim_product["ProductStatus"].to_numpy()
pop *= np.where(st == "Discontinued", 0.35, 1.0)
pop *= np.where(st == "New", 0.70, 1.0)
pop[trap_idx] *= 2.6
prod_p = pop / pop.sum()


# ===================================================================
# 5. DIM_CUSTOMER
# ===================================================================
FIRST_M = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan",
           "Krishna", "Ishaan", "Rohan", "Kabir", "Aryan", "Dhruv", "Karthik", "Rahul",
           "Nikhil", "Siddharth", "Manish", "Rajesh", "Suresh", "Anil", "Vikram", "Deepak",
           "Farhan", "Imran", "Harpreet", "Gurpreet", "Tenzin", "Yash", "Naveen", "Sandeep"]
FIRST_F = ["Ananya", "Diya", "Aadhya", "Saanvi", "Ishita", "Kavya", "Meera", "Riya",
           "Sneha", "Pooja", "Neha", "Priya", "Anjali", "Divya", "Shreya", "Nandini",
           "Lakshmi", "Sunita", "Rekha", "Geeta", "Zoya", "Ayesha", "Simran", "Manpreet",
           "Bhavya", "Tanvi", "Nisha", "Deepa", "Ritu", "Farah", "Anita", "Tara"]
LAST = ["Sharma", "Verma", "Gupta", "Patel", "Reddy", "Nair", "Iyer", "Menon",
        "Rao", "Naidu", "Chatterjee", "Banerjee", "Mukherjee", "Das", "Bose", "Ghosh",
        "Singh", "Kaur", "Chauhan", "Yadav", "Mishra", "Tiwari", "Pandey", "Joshi",
        "Desai", "Shah", "Mehta", "Trivedi", "Kulkarni", "Deshpande", "Jadhav", "Pawar",
        "Khan", "Ahmed", "Sheikh", "Ansari", "Fernandes", "Pillai", "Krishnan",
        "Agarwal", "Bansal", "Goyal", "Malhotra", "Kapoor", "Chopra", "Sethi", "Bhat"]

SEGMENTS = ["Consumer", "Small Business", "Corporate", "Enterprise"]
SEG_P = [0.58, 0.23, 0.14, 0.05]
SEG_ORDER_W = {"Consumer": 1.00, "Small Business": 0.72, "Corporate": 0.44, "Enterprise": 0.24}
SEG_LINES = {"Consumer": 1.5, "Small Business": 2.3, "Corporate": 3.2, "Enterprise": 4.2}
SEG_QTY = {"Consumer": 1.00, "Small Business": 1.40, "Corporate": 1.90, "Enterprise": 2.60}
SEG_PRICE = {"Consumer": 1.00, "Small Business": 1.12, "Corporate": 1.32, "Enterprise": 1.60}

c_seg = rng.choice(SEGMENTS, size=N_CUSTOMERS, p=SEG_P)
c_reg_idx = rng.choice(N_REGIONS, size=N_CUSTOMERS, p=reg_p)

is_f = rng.random(N_CUSTOMERS) < 0.47
c_first = np.where(is_f, rng.choice(FIRST_F, N_CUSTOMERS), rng.choice(FIRST_M, N_CUSTOMERS))
c_last = rng.choice(LAST, N_CUSTOMERS)
c_name = [f"{f} {l}" for f, l in zip(c_first, c_last)]
c_gender = np.where(is_f, "Female", "Male")

age_base = {"Consumer": 33, "Small Business": 39, "Corporate": 43, "Enterprise": 46}
c_age = np.clip(np.round(rng.normal([age_base[s] for s in c_seg], 10.0)), 18, 78).astype(int)
c_dob = pd.Timestamp(END) - pd.to_timedelta(c_age * 365 + rng.integers(0, 365, N_CUSTOMERS),
                                            unit="D")

c_agegroup = pd.cut(c_age, bins=[0, 24, 34, 44, 54, 64, 200],
                    labels=["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]).astype(str)

join_off = np.where(rng.random(N_CUSTOMERS) < 0.55,
                    -rng.integers(1, 1200, N_CUSTOMERS),
                    (rng.beta(1.5, 2.0, N_CUSTOMERS) * WINDOW).astype(int))
c_join = pd.to_datetime(START) + pd.to_timedelta(join_off, unit="D")

sr = rng.random(N_CUSTOMERS)
c_status = np.select([sr < 0.76, sr < 0.93], ["Active", "Dormant"], default="Churned")

dim_customer = pd.DataFrame({
    "CustomerID": [f"C{i:05d}" for i in range(1, N_CUSTOMERS + 1)],
    "CustomerName": c_name, "Gender": c_gender, "DateOfBirth": c_dob,
    "Age": c_age, "AgeGroup": c_agegroup, "Segment": c_seg, "JoinDate": c_join,
    "City": dim_region["City"].to_numpy()[c_reg_idx],
    "State": dim_region["State"].to_numpy()[c_reg_idx],
    "RegionID": dim_region["RegionID"].to_numpy()[c_reg_idx],
    "CustomerStatus": c_status,
})

# Tenure matters: a 2025 joiner cannot have ordered in 2022, so weight
# order propensity by the share of the window the customer was active.
tenure = np.clip((pd.Timestamp(END) - c_join).days.to_numpy() / WINDOW, 0.05, 1.0)
cust_w = (np.array([SEG_ORDER_W[s] for s in c_seg])
          * (rng.pareto(2.0, N_CUSTOMERS) + 0.35)
          * np.where(c_status == "Churned", 0.30, 1.0)
          * np.where(c_status == "Dormant", 0.60, 1.0)
          * tenure)
cust_p = cust_w / cust_w.sum()


# ===================================================================
# 6. FACT_SALES  (clean build; defects injected in part 2)
# ===================================================================
o_cust = rng.choice(N_CUSTOMERS, size=N_ORDERS, p=cust_p)
o_seg = c_seg[o_cust]
o_reg_idx = c_reg_idx[o_cust]
o_date = rng.choice(day_values, size=N_ORDERS, p=day_p)

join_np = c_join.to_numpy()
o_join = join_np[o_cust]
viol = np.flatnonzero(o_date < o_join)
for i in viol:
    s = min(int(np.searchsorted(day_values, o_join[i], side="left")), len(day_values) - 1)
    lo = cum_p[s - 1] if s > 0 else 0.0
    draw = lo + rng.random() * (1.0 - lo)
    o_date[i] = day_values[min(int(np.searchsorted(cum_p, draw)), len(day_values) - 1)]

# --- Channel mix by segment ---------------------------------------
CH_MIX = {                       # Website, Mobile App, Retail Store, Marketplace
    "Consumer":       [0.32, 0.27, 0.24, 0.17],
    "Small Business": [0.38, 0.14, 0.30, 0.18],
    "Corporate":      [0.36, 0.08, 0.36, 0.20],
    "Enterprise":     [0.33, 0.05, 0.44, 0.18],
}
o_chan = np.empty(N_ORDERS, dtype=object)
for s in SEGMENTS:
    m = o_seg == s
    o_chan[m] = rng.choice(CH_IDS, size=int(m.sum()), p=CH_MIX[s])

# --- Payment mix by channel ---------------------------------------
PAYMENTS = ["Credit Card", "Debit Card", "UPI", "Cash", "Net Banking", "Wallet"]
PAY_MIX = {
    "CH01": [0.24, 0.14, 0.38, 0.02, 0.12, 0.10],     # Website
    "CH02": [0.18, 0.12, 0.48, 0.02, 0.06, 0.14],     # Mobile App
    "CH03": [0.20, 0.18, 0.30, 0.28, 0.01, 0.03],     # Retail Store
    "CH04": [0.22, 0.14, 0.40, 0.08, 0.06, 0.10],     # Marketplace
}
o_pay = np.empty(N_ORDERS, dtype=object)
for ch in CH_IDS:
    m = o_chan == ch
    o_pay[m] = rng.choice(PAYMENTS, size=int(m.sum()), p=PAY_MIX[ch])

# UPI adoption grows over the period at the expense of Debit Card and Cash.
yr = pd.DatetimeIndex(o_date).year.to_numpy()
shift_p = np.select([yr == 2022, yr == 2023, yr == 2024, yr == 2025],
                    [0.00, 0.07, 0.14, 0.21], default=0.0)
sw = (rng.random(N_ORDERS) < shift_p) & np.isin(o_pay, ["Debit Card", "Cash"])
o_pay = np.where(sw, "UPI", o_pay)

# --- Explode orders into lines ------------------------------------
lines = np.clip(1 + rng.poisson(np.array([SEG_LINES[s] for s in o_seg]) - 0.7), 1, 12)
N_LINES = int(lines.sum())
oi = np.repeat(np.arange(N_ORDERS), lines)
line_no = np.concatenate([np.arange(1, k + 1) for k in lines])

f_prod = rng.choice(N_PRODUCTS, size=N_LINES, p=prod_p)
f_cat = dim_product["Category"].to_numpy()[f_prod]
f_prem = prem[f_prod]
f_seg = o_seg[oi]
f_reg = o_reg_idx[oi]
f_date = o_date[oi]
f_chan = o_chan[oi]
f_month = pd.DatetimeIndex(f_date).month.to_numpy()

# --- Quantity: realistic retail shape ------------------------------
lam = (np.array([CATS[c]["qty_lam"] for c in f_cat])
       * np.array([SEG_QTY[s] for s in f_seg])
       * np.where(f_prem, 0.45, 1.0))
quantity = np.clip(1 + rng.poisson(lam), 1, 20)

# A thin tail of genuine bulk purchases, concentrated where they make sense.
bulk_p = np.where(f_cat == "Office Supplies", 0.020, 0.002)
bulk_p = np.where((f_cat == "Office Supplies") & np.isin(f_seg, ["Corporate", "Enterprise"]),
                  0.060, bulk_p)
bulk_p = np.where(f_cat == "Accessories", 0.010, bulk_p)
bulk = rng.random(N_LINES) < bulk_p
nb = int(bulk.sum())
tier = rng.choice([0, 1, 2], size=nb, p=[0.75, 0.20, 0.05])
bulk_qty = np.where(tier == 0, rng.integers(21, 51, nb),
                    np.where(tier == 1, rng.integers(51, 101, nb), rng.integers(101, 201, nb)))
quantity[bulk] = bulk_qty

# --- Unit price ----------------------------------------------------
list_price = dim_product["ListPrice"].to_numpy()[f_prod]
unit_price = (list_price
              * rng.normal(1.0, 0.030, N_LINES)
              * np.array([SEG_PRICE[s] for s in f_seg]) ** 0.30
              * reg_value_mult[f_reg] ** 0.5)
unit_price = np.round(np.maximum(unit_price, 5.0), 2)

# --- Discount: 0 to 0.40, deeper in festive months and on clearance -
disc = rng.beta(1.8, 7.0, N_LINES) * 0.40
disc = np.where(np.isin(f_month, [10, 11, 12]), np.minimum(disc * 1.45 + 0.03, 0.40), disc)
pst = dim_product["ProductStatus"].to_numpy()[f_prod]
disc = np.where(pst == "Clearance", np.minimum(disc + 0.15, 0.40), disc)
disc = np.where(pst == "Discontinued", np.minimum(disc + 0.08, 0.40), disc)
disc = np.where(f_seg == "Enterprise", np.minimum(disc + 0.05, 0.40), disc)
disc = np.where(f_seg == "Corporate", np.minimum(disc + 0.03, 0.40), disc)
# Thin-margin categories are never discounted as deeply as stationery:
# a 40% cut on a 21%-margin laptop would not survive a merchandising review.
disc = np.round(np.minimum(disc, np.array([CATS[c]["dcap"] for c in f_cat])), 2)

sales_amount = np.round(quantity * unit_price * (1 - disc), 2)
std_cost = dim_product["StandardCost"].to_numpy()[f_prod]
# Channel economics: marketplace commission and store overhead land in cost,
# so channel margin differs even for the same basket.
CH_COST = {"CH01": 1.000, "CH02": 0.995, "CH03": 1.020, "CH04": 1.060}
cost_amount = np.round(quantity * std_cost * rng.normal(1.005, 0.020, N_LINES)
                       * np.array([CH_COST[c] for c in f_chan]), 2)
profit_amount = np.round(sales_amount - cost_amount, 2)

# --- Order status: 93% Completed / 4% Returned / 3% Cancelled ------
cat_ret = {"Furniture": 1.9, "Appliances": 1.7, "Technology": 1.0,
           "Accessories": 0.9, "Office Supplies": 0.5}
ch_ret = {"CH01": 1.15, "CH02": 1.10, "CH03": 0.45, "CH04": 1.35}
line_ret_w = np.array([cat_ret[c] for c in f_cat])
order_ret_w = pd.Series(line_ret_w).groupby(oi).mean().to_numpy()
order_ret_w = order_ret_w * np.array([ch_ret[c] for c in o_chan])

ret_prob = np.clip(0.040 * order_ret_w / order_ret_w.mean(), 0.004, 0.16)
u = rng.random(N_ORDERS)
o_status = np.where(u < ret_prob, "Returned",
                    np.where(u < ret_prob + 0.030, "Cancelled", "Completed"))
f_status = o_status[oi]
return_flag = f_status == "Returned"

# --- Shipping days: channel + zone + category ----------------------
CH_SHIP = {"CH01": (3, 1.2), "CH02": (3, 1.0), "CH03": (1, 0.4), "CH04": (4, 1.6)}
base = np.array([CH_SHIP[c][0] for c in f_chan])
lamb = np.array([CH_SHIP[c][1] for c in f_chan])
ship = base + rng.poisson(lamb) + zone_ship_add[f_reg]
ship = ship + np.where(np.isin(f_cat, ["Furniture", "Appliances"]), rng.poisson(1.4, N_LINES), 0)
ship = np.clip(ship, 1, 14)

order_id = np.array([f"ORD-{y}-{i:06d}" for i, y in zip(np.arange(1, N_ORDERS + 1), yr)])
f_order = order_id[oi]
f_line = np.array([f"{o}-{n:02d}" for o, n in zip(f_order, line_no)])

fact = pd.DataFrame({
    "OrderID": f_order, "OrderLineID": f_line, "OrderDate": f_date,
    "CustomerID": dim_customer["CustomerID"].to_numpy()[o_cust[oi]],
    "ProductID": dim_product["ProductID"].to_numpy()[f_prod],
    "RegionID": dim_region["RegionID"].to_numpy()[f_reg],
    "ChannelID": f_chan,
    "Quantity": quantity, "UnitPrice": unit_price, "DiscountPercent": disc,
    "SalesAmount": sales_amount, "CostAmount": cost_amount, "ProfitAmount": profit_amount,
    "PaymentMethod": o_pay[oi], "OrderStatus": f_status,
    "ReturnFlag": return_flag, "ShippingDays": ship,
}).sort_values(["OrderDate", "OrderID", "OrderLineID"]).reset_index(drop=True)

N_FACT = len(fact)
print(f"[build] orders={N_ORDERS:,}  fact rows={N_FACT:,}  redrawn dates={len(viol):,}")


# ===================================================================
# 7. DIM_USERREGION  (RLS)  -- 100% valid
# ===================================================================
ZONE_HEADS = {
    "North":   ("north.head@contoso-retail.in", "Rajesh Khanna"),
    "West":    ("west.head@contoso-retail.in", "Meera Desai"),
    "South":   ("south.head@contoso-retail.in", "Karthik Iyer"),
    "East":    ("east.head@contoso-retail.in", "Ananya Banerjee"),
    "Central": ("central.head@contoso-retail.in", "Vikram Chauhan"),
}
RM_NAMES = ["Aditya Sharma", "Priya Nair", "Sandeep Reddy", "Nisha Kulkarni",
            "Rohit Malhotra", "Kavya Menon", "Imran Ansari", "Deepa Ghosh",
            "Harish Pillai", "Sneha Joshi"]
rm_lookup = {}
for i, reg in enumerate(GEO):
    slug = (reg.lower().replace(" & ", "-").replace(" ", "-"))
    rm_lookup[reg] = (f"{slug}.rm@contoso-retail.in", RM_NAMES[i % len(RM_NAMES)])

ur = []
for _, r in dim_region.iterrows():
    ur.append(("national.head@contoso-retail.in", "Koushik Malla", "National Head",
               r["Zone"], r["Region"], r["RegionID"]))
    mail, nm = ZONE_HEADS[r["Zone"]]
    ur.append((mail, nm, "Zone Manager", r["Zone"], r["Region"], r["RegionID"]))
    mail, nm = rm_lookup[r["Region"]]
    ur.append((mail, nm, "Regional Manager", r["Zone"], r["Region"], r["RegionID"]))

dim_userregion = pd.DataFrame(
    ur, columns=["UserPrincipalName", "UserName", "RoleName", "Zone", "Region", "RegionID"]
).sort_values(["RoleName", "UserPrincipalName", "RegionID"]).reset_index(drop=True)


# ===================================================================
# 8. DEFECT INJECTION
# ===================================================================
class Picker:
    """Hands out disjoint row positions so injected defects never collide."""

    def __init__(self, n, rng):
        self.pool = rng.permutation(n)
        self.i = 0

    def take(self, k):
        sel = self.pool[self.i:self.i + k]
        self.i += k
        return sel


def n_of(frac, n):
    return int(round(frac * n))


PLACEHOLDER_TEXT = ["N/A", "NA", "-", "Unknown", "unknown", "NULL", ""]

def variants(v, extra=()):
    """Casing / whitespace variants of v, never including v itself."""
    return [x for x in [v.lower(), v.upper(), v.title(), f" {v}", f"{v} ", *extra]
            if x != v]


GENDER_VAR = {"Male": variants("Male", ("M", "m")),
              "Female": variants("Female", ("F", "f"))}
SEGMENT_VAR = {s: variants(s) for s in SEGMENTS}
CATEGORY_VAR = {c: variants(c) for c in cat_names}
PAYMENT_VAR = {p: variants(p) for p in PAYMENTS}
STATUS_VAR = {s: variants(s) for s in ["Completed", "Returned", "Cancelled"]}


def text_variants(series, table, colname, mapping, frac, ids, picker,
                  reason="Inconsistent capitalisation / stray whitespace",
                  resolution="Trim, then map to the canonical value list"):
    s = series.to_numpy(dtype=object).copy()
    for i in picker.take(n_of(frac, len(s))):
        opts = mapping.get(s[i])
        if not opts:
            continue
        before = s[i]
        s[i] = opts[rng.integers(len(opts))]
        log(table, colname, "Text Inconsistency", ids[i], before, s[i],
            "Low", reason, resolution)
    return pd.Series(s, dtype=object)


def pad_variants(series, table, colname, frac, ids, picker):
    s = series.to_numpy(dtype=object).copy()
    pads = [("  ", ""), ("", "  "), (" ", " "), (" ", ""), ("", " ")]
    for i in picker.take(n_of(frac, len(s))):
        if isinstance(s[i], str) and s[i].strip():
            L, R = pads[rng.integers(len(pads))]
            before = s[i]
            s[i] = L + s[i] + R
            log(table, colname, "Whitespace", ids[i], before, repr(s[i]),
                "Low", "Leading or trailing whitespace", "Apply Text.Trim")
    return pd.Series(s, dtype=object)


def make_missing(series, table, colname, frac, ids, picker, pool=None,
                 resolution="Replace placeholder with null, then decide impute vs. leave blank"):
    pool = PLACEHOLDER_TEXT if pool is None else pool
    s = series.to_numpy(dtype=object).copy()
    for i in picker.take(n_of(frac, len(s))):
        before = s[i]
        s[i] = pool[rng.integers(len(pool))]
        log(table, colname, "Missing Value", ids[i], before,
            "(blank)" if s[i] == "" else s[i], "Medium",
            "Value absent in source system", resolution)
    return pd.Series(s, dtype=object)


def iso(dtseries):
    return pd.to_datetime(dtseries).dt.strftime("%Y-%m-%d").astype(object)


# -------------------------------------------------------------------
# 8a. FACT_SALES
# -------------------------------------------------------------------
fid = fact["OrderLineID"].to_numpy(dtype=object)

qty = fact["Quantity"].to_numpy().astype(float).copy()
up = fact["UnitPrice"].to_numpy().copy()
dsc = fact["DiscountPercent"].to_numpy().copy()
sa = fact["SalesAmount"].to_numpy().copy()
ca = fact["CostAmount"].to_numpy().copy()
pa = fact["ProfitAmount"].to_numpy().copy()
rf = fact["ReturnFlag"].to_numpy().copy()
cust_col = fact["CustomerID"].to_numpy(dtype=object).copy()
prod_col = fact["ProductID"].to_numpy(dtype=object).copy()
reg_col = fact["RegionID"].to_numpy(dtype=object).copy()

pk = Picker(N_FACT, rng)

# -- Zero quantity (8 rows)
for i in pk.take(8):
    log("Fact_Sales", "Quantity", "Invalid Value", fid[i], ">= 1", "0", "High",
        "Zero quantity on a priced order line is not a valid transaction",
        "Flag in a data-quality query; exclude from unit measures pending correction")
    qty[i] = 0

# -- Negative quantity keyed as a credit note (8 rows, amounts kept consistent)
for i in pk.take(8):
    q_new = -int(rng.integers(1, 5))
    log("Fact_Sales", "Quantity", "Invalid Value", fid[i], ">= 1", str(q_new), "High",
        "Return keyed as a negative sales line instead of a credit document",
        "Treat as a credit note or exclude; do not let it silently net off unit volume")
    qty[i] = q_new
    sa[i] = -abs(sa[i])
    ca[i] = -abs(ca[i])
    pa[i] = round(sa[i] - ca[i], 2)

# -- Invalid discount (8 rows)
INVALID_DISC = [1.05, 1.10, 1.25, 1.50, 2.00]
for i in pk.take(8):
    v = INVALID_DISC[rng.integers(len(INVALID_DISC))]
    log("Fact_Sales", "DiscountPercent", "Invalid Value", fid[i], "0.00 - 0.40",
        f"{v:.2f}", "High", "Discount above 100% is not possible",
        "Filter out or cap; verify SalesAmount separately as it was not recalculated")
    dsc[i] = v

# -- SalesAmount does not match the pricing formula (700 rows)
for i in pk.take(700):
    before = sa[i]
    if rng.random() < 0.8:
        sa[i] = round(before * float(rng.uniform(1.02, 1.10)) *
                      (1 if rng.random() < 0.5 else -1) ** 0, 2)
        sev, why = "Medium", "Rounding / re-pricing drift not reflected in the line total"
    else:
        sa[i] = round(before * 10.0, 2)
        sev, why = "High", "Decimal shift on entry (value out by a factor of 10)"
    pa[i] = round(sa[i] - ca[i], 2)
    log("Fact_Sales", "SalesAmount", "Business Rule Violation", fid[i],
        f"{round(qty[i] * up[i] * (1 - dsc[i]), 2)}", f"{sa[i]}", sev, why,
        "Recompute as Quantity * UnitPrice * (1 - DiscountPercent) or quarantine the row")

# -- ProfitAmount does not match SalesAmount - CostAmount (350 rows)
for i in pk.take(350):
    before = pa[i]
    pa[i] = round((sa[i] - ca[i]) * float(rng.uniform(0.75, 1.25)), 2)
    log("Fact_Sales", "ProfitAmount", "Business Rule Violation", fid[i],
        f"{round(sa[i] - ca[i], 2)}", f"{pa[i]}", "Medium",
        "Profit not recalculated after a cost or price adjustment",
        "Recompute as SalesAmount - CostAmount; negative profit is valid and must be kept")

# -- ReturnFlag contradicts OrderStatus (12 rows)
status_arr = fact["OrderStatus"].to_numpy(dtype=object).copy()
for i in pk.take(12):
    expected = status_arr[i] == "Returned"
    rf[i] = not expected
    log("Fact_Sales", "ReturnFlag", "Business Rule Violation", fid[i],
        str(expected).upper(), str(bool(rf[i])).upper(), "Medium",
        f"ReturnFlag disagrees with OrderStatus '{status_arr[i]}'",
        "Reconcile against OrderStatus; OrderStatus is the system of record")

# -- Orphan foreign keys
ORPH_C = [f"C9{i:04d}" for i in range(1, 7)]
ORPH_P = [f"P9{i:04d}" for i in range(1, 7)]
ORPH_R = ["R901", "R902"]
for i in pk.take(15):
    v = ORPH_C[rng.integers(len(ORPH_C))]
    log("Fact_Sales", "CustomerID", "Orphan Foreign Key", fid[i],
        "An ID present in Dim_Customer", v, "High",
        "Customer record never loaded into the customer master",
        "Add an Unknown member to Dim_Customer or exclude; quantify the revenue impact")
    cust_col[i] = v
for i in pk.take(15):
    v = ORPH_P[rng.integers(len(ORPH_P))]
    log("Fact_Sales", "ProductID", "Orphan Foreign Key", fid[i],
        "An ID present in Dim_Product", v, "High",
        "Product record never loaded into the product master",
        "Add an Unknown member to Dim_Product or exclude; quantify the revenue impact")
    prod_col[i] = v
for i in pk.take(4):
    v = ORPH_R[rng.integers(len(ORPH_R))]
    log("Fact_Sales", "RegionID", "Orphan Foreign Key", fid[i],
        "An ID present in Dim_Region", v, "High",
        "Region code retired but still present in transactions",
        "Map to the current region or add an Unknown member")
    reg_col[i] = v

# -- OrderDate: ~1% alternate representations -----------------------
# Slash formats are applied only where day > 12, so DD/MM and MM/DD can
# never be silently misread as one another under the wrong locale.
d_ser = pd.to_datetime(pd.Series(fact["OrderDate"].to_numpy()))
date_txt = d_ser.dt.strftime("%Y-%m-%d").to_numpy(dtype=object)
day_num = d_ser.dt.day.to_numpy()
cand = np.array([i for i in pk.take(n_of(0.017, N_FACT)) if day_num[i] > 12])[:n_of(0.010, N_FACT)]
for i in cand:
    ts = d_ser.iloc[int(i)]
    style = rng.choice(["dmy", "mdy", "dMy", "ymd_slash"], p=[0.30, 0.22, 0.26, 0.22])
    new = {"dmy": ts.strftime("%d/%m/%Y"), "mdy": ts.strftime("%m/%d/%Y"),
           "dMy": ts.strftime("%d-%b-%Y"), "ymd_slash": ts.strftime("%Y/%m/%d")}[style]
    log("Fact_Sales", "OrderDate", "Mixed Date Format", fid[i],
        date_txt[i], new, "Medium",
        f"Date exported in {style.upper()} format by an upstream system "
        f"(day > 12, so the true date is unambiguous)",
        "Split by format or use Table.TransformColumns with an explicit locale, then convert to Date")
    date_txt[i] = new

# -- ShippingDays: deliberately delivered as text -------------------
ship_txt = np.array([str(int(v)) for v in fact["ShippingDays"].to_numpy()], dtype=object)
for i in pk.take(n_of(0.010, N_FACT)):
    log("Fact_Sales", "ShippingDays", "Missing Value", fid[i], ship_txt[i], "(blank)",
        "Medium", "Carrier did not return a delivery confirmation",
        "Replace with null; keep nullable rather than imputing a delivery time")
    ship_txt[i] = ""
for i in pk.take(n_of(0.010, N_FACT)):
    log("Fact_Sales", "ShippingDays", "Placeholder Value", fid[i], ship_txt[i], "-",
        "Medium", "Dash used as a not-recorded placeholder",
        "Replace '-' with null before changing the column type to Whole Number")
    ship_txt[i] = "-"
SHIP_TOKENS = ["N/A", "NA", "?", "unknown", "Unknown"]
for i in pk.take(n_of(0.010, N_FACT)):
    v = SHIP_TOKENS[rng.integers(len(SHIP_TOKENS))]
    log("Fact_Sales", "ShippingDays", "Placeholder Value", fid[i], ship_txt[i], v,
        "Medium", "Free-text placeholder written into a numeric field",
        "Replace the placeholder token with null, then convert to Whole Number")
    ship_txt[i] = v

# -- PaymentMethod --------------------------------------------------
pay_col = fact["PaymentMethod"].to_numpy(dtype=object).copy()
for i in pk.take(n_of(0.010, N_FACT)):
    v = PLACEHOLDER_TEXT[rng.integers(len(PLACEHOLDER_TEXT))]
    log("Fact_Sales", "PaymentMethod", "Missing Value", fid[i], pay_col[i],
        "(blank)" if v == "" else v, "Low",
        "Payment method not captured at checkout",
        "Replace placeholders with null and group as 'Not Captured' in reporting")
    pay_col[i] = v
pay_col = text_variants(pd.Series(pay_col, dtype=object), "Fact_Sales", "PaymentMethod",
                        PAYMENT_VAR, 0.010, fid, pk).to_numpy(dtype=object)

# -- OrderStatus ----------------------------------------------------
status_arr = text_variants(pd.Series(status_arr, dtype=object), "Fact_Sales", "OrderStatus",
                           STATUS_VAR, 0.010, fid, pk).to_numpy(dtype=object)

fact_out = pd.DataFrame({
    "OrderID": fact["OrderID"].astype(object),
    "OrderLineID": fact["OrderLineID"].astype(object),
    "OrderDate": pd.Series(date_txt, dtype=object),
    "CustomerID": pd.Series(cust_col, dtype=object),
    "ProductID": pd.Series(prod_col, dtype=object),
    "RegionID": pd.Series(reg_col, dtype=object),
    "ChannelID": fact["ChannelID"].astype(object),
    "Quantity": pd.Series([str(int(v)) for v in qty], dtype=object),
    "UnitPrice": pd.Series([f"{v:.2f}" for v in up], dtype=object),
    "DiscountPercent": pd.Series([f"{v:.2f}" for v in dsc], dtype=object),
    "SalesAmount": pd.Series([f"{v:.2f}" for v in sa], dtype=object),
    "CostAmount": pd.Series([f"{v:.2f}" for v in ca], dtype=object),
    "ProfitAmount": pd.Series([f"{v:.2f}" for v in pa], dtype=object),
    "PaymentMethod": pd.Series(pay_col, dtype=object),
    "OrderStatus": pd.Series(status_arr, dtype=object),
    "ReturnFlag": pd.Series(np.where(rf, "TRUE", "FALSE"), dtype=object),
    "ShippingDays": pd.Series(ship_txt, dtype=object),
})

# -------------------------------------------------------------------
# 8b. DIM_CUSTOMER
# -------------------------------------------------------------------
cid = dim_customer["CustomerID"].to_numpy(dtype=object)
age_arr = dim_customer["Age"].to_numpy().astype(int).copy()
ck = Picker(N_CUSTOMERS, rng)

for i in ck.take(5):
    bad = int(rng.choice([0, 121, 135, -5, -12]))
    log("Dim_Customer", "Age", "Invalid Value", cid[i], str(age_arr[i]), str(bad), "Medium",
        "Age outside a plausible range for a retail customer",
        "Recompute age from DateOfBirth as at the reporting date")
    age_arr[i] = bad

cust_out = pd.DataFrame({
    "CustomerID": pd.Series(cid, dtype=object),
    "CustomerName": dim_customer["CustomerName"].astype(object),
    "Gender": dim_customer["Gender"].astype(object),
    "DateOfBirth": iso(dim_customer["DateOfBirth"]),
    "Age": pd.Series([str(v) for v in age_arr], dtype=object),
    "AgeGroup": dim_customer["AgeGroup"].astype(object),
    "Segment": dim_customer["Segment"].astype(object),
    "JoinDate": iso(dim_customer["JoinDate"]),
    "City": dim_customer["City"].astype(object),
    "State": dim_customer["State"].astype(object),
    "RegionID": dim_customer["RegionID"].astype(object),
    "CustomerStatus": dim_customer["CustomerStatus"].astype(object),
})

cust_out["Gender"] = text_variants(cust_out["Gender"], "Dim_Customer", "Gender",
                                   GENDER_VAR, 0.015, cid, ck)
cust_out["Segment"] = text_variants(cust_out["Segment"], "Dim_Customer", "Segment",
                                    SEGMENT_VAR, 0.015, cid, ck)
cust_out["City"] = pad_variants(cust_out["City"], "Dim_Customer", "City", 0.012, cid, ck)
cust_out["State"] = pad_variants(cust_out["State"], "Dim_Customer", "State", 0.010, cid, ck)
cust_out["CustomerName"] = pad_variants(cust_out["CustomerName"], "Dim_Customer",
                                        "CustomerName", 0.010, cid, ck)

cust_out["CustomerName"] = make_missing(cust_out["CustomerName"], "Dim_Customer",
                                        "CustomerName", 0.003, cid, ck)
cust_out["Gender"] = make_missing(cust_out["Gender"], "Dim_Customer", "Gender",
                                  0.003, cid, ck)
cust_out["AgeGroup"] = make_missing(
    cust_out["AgeGroup"], "Dim_Customer", "AgeGroup", 0.003, cid, ck,
    resolution="Rebuild the band from Age / DateOfBirth rather than dropping the row")
cust_out["JoinDate"] = make_missing(cust_out["JoinDate"], "Dim_Customer", "JoinDate",
                                    0.003, cid, ck)
cust_out["City"] = make_missing(
    cust_out["City"], "Dim_Customer", "City", 0.002, cid, ck,
    resolution="Recover by joining RegionID to Dim_Region")
cust_out["State"] = make_missing(
    cust_out["State"], "Dim_Customer", "State", 0.002, cid, ck,
    resolution="Recover by joining RegionID to Dim_Region")

# -- Duplicates: 7 identical + 3 conflicting
dup_id = ck.take(10)
exact = cust_out.iloc[dup_id[:7]].copy()
for i in dup_id[:7]:
    log("Dim_Customer", "CustomerID", "Duplicate Key (identical)", cid[i],
        "One row per CustomerID", "Two identical rows", "High",
        "Customer master extracted twice; both rows agree on every attribute",
        "Remove Duplicates - safe, no information is lost")

conf = cust_out.iloc[dup_id[7:]].copy().reset_index(drop=True)
alt = dim_region.sample(3, random_state=11).reset_index(drop=True)
conf["City"] = alt["City"].astype(object)
conf["State"] = alt["State"].astype(object)
conf["RegionID"] = alt["RegionID"].astype(object)
conf["Segment"] = ["Enterprise", "Corporate", "Consumer"]
conf["CustomerStatus"] = ["Churned", "Active", "Dormant"]
for j, i in enumerate(dup_id[7:]):
    log("Dim_Customer", "CustomerID", "Duplicate Key (conflicting)", cid[i],
        "One row per CustomerID",
        f"Second row differs on City/State/RegionID/Segment/CustomerStatus "
        f"(e.g. Segment '{conf.loc[j, 'Segment']}')", "High",
        "Same customer maintained differently in two source systems",
        "Do not blanket-dedupe: apply a survivorship rule (latest record wins) "
        "and document the choice")

cust_out = pd.concat([cust_out, exact, conf], ignore_index=True)
cust_out = cust_out.sort_values("CustomerID", kind="stable").reset_index(drop=True)

# -------------------------------------------------------------------
# 8c. DIM_PRODUCT
# -------------------------------------------------------------------
pid = dim_product["ProductID"].to_numpy(dtype=object)
lp = dim_product["ListPrice"].to_numpy().copy()
sc = dim_product["StandardCost"].to_numpy().copy()
ppk = Picker(N_PRODUCTS, rng)

for i in ppk.take(5):
    new = round(float(lp[i]) * float(rng.uniform(1.05, 1.25)), 2)
    log("Dim_Product", "StandardCost", "Business Rule Violation", pid[i],
        f"< ListPrice ({lp[i]:.2f})", f"{new:.2f}", "Medium",
        "Standard cost exceeds list price, so the SKU loses money at full price",
        "Verify with merchandising; either correct the cost or confirm it is a genuine loss leader")
    sc[i] = new

prod_out = pd.DataFrame({
    "ProductID": pd.Series(pid, dtype=object),
    "ProductName": dim_product["ProductName"].astype(object),
    "Category": dim_product["Category"].astype(object),
    "SubCategory": dim_product["SubCategory"].astype(object),
    "Brand": dim_product["Brand"].astype(object),
    "LaunchDate": iso(dim_product["LaunchDate"]),
    "ProductStatus": dim_product["ProductStatus"].astype(object),
    "StandardCost": pd.Series([f"{v:.2f}" for v in sc], dtype=object),
    "ListPrice": pd.Series([f"{v:.2f}" for v in lp], dtype=object),
})

prod_out["Category"] = text_variants(prod_out["Category"], "Dim_Product", "Category",
                                     CATEGORY_VAR, 0.015, pid, ppk)
prod_out["SubCategory"] = pad_variants(prod_out["SubCategory"], "Dim_Product",
                                       "SubCategory", 0.012, pid, ppk)
prod_out["Brand"] = pad_variants(prod_out["Brand"], "Dim_Product", "Brand",
                                 0.012, pid, ppk)
prod_out["Brand"] = make_missing(prod_out["Brand"], "Dim_Product", "Brand",
                                 0.0035, pid, ppk)
prod_out["LaunchDate"] = make_missing(prod_out["LaunchDate"], "Dim_Product", "LaunchDate",
                                      0.0035, pid, ppk)

pdup = ppk.take(5)
p_exact = prod_out.iloc[pdup[:3]].copy()
for i in pdup[:3]:
    log("Dim_Product", "ProductID", "Duplicate Key (identical)", pid[i],
        "One row per ProductID", "Two identical rows", "High",
        "Product master extracted twice; both rows agree on every attribute",
        "Remove Duplicates - safe, no information is lost")

p_conf = prod_out.iloc[pdup[3:]].copy().reset_index(drop=True)
p_conf["ProductStatus"] = ["Discontinued", "Clearance"]
p_conf["ListPrice"] = [f"{float(v) * m:.2f}"
                       for v, m in zip(p_conf["ListPrice"], [1.12, 0.90])]
p_conf["Brand"] = [str(b).strip().lower() for b in p_conf["Brand"]]
for j, i in enumerate(pdup[3:]):
    log("Dim_Product", "ProductID", "Duplicate Key (conflicting)", pid[i],
        "One row per ProductID",
        f"Second row differs on ProductStatus '{p_conf.loc[j, 'ProductStatus']}', "
        f"ListPrice {p_conf.loc[j, 'ListPrice']} and Brand casing", "High",
        "Price revision loaded as a new row instead of updating the existing one",
        "Keep the current record (survivorship rule) and document which attributes changed")

prod_out = pd.concat([prod_out, p_exact, p_conf], ignore_index=True)
prod_out = prod_out.sort_values("ProductID", kind="stable").reset_index(drop=True)

# -------------------------------------------------------------------
# 8d. Clean tables rendered as text
# -------------------------------------------------------------------
date_out = dim_date.copy()
date_out["Date"] = date_out["Date"].dt.strftime("%Y-%m-%d")
date_out["IsWeekend"] = np.where(date_out["IsWeekend"], "TRUE", "FALSE")
date_out["IsHoliday"] = np.where(date_out["IsHoliday"], "TRUE", "FALSE")


# ===================================================================
# 9. EXPORT CSVs
# ===================================================================
fact_out.to_csv(OUT / "Fact_Sales.csv", index=False, encoding="utf-8")
cust_out.to_csv(OUT / "Dim_Customer.csv", index=False, encoding="utf-8")
prod_out.to_csv(OUT / "Dim_Product.csv", index=False, encoding="utf-8")
dim_region.to_csv(OUT / "Dim_Region.csv", index=False, encoding="utf-8")
date_out.to_csv(OUT / "Dim_Date.csv", index=False, encoding="utf-8")
dim_userregion.to_csv(OUT / "Dim_UserRegion.csv", index=False, encoding="utf-8")
dim_channel.to_csv(OUT / "Dim_Channel.csv", index=False, encoding="utf-8")


# ===================================================================
# 10. ISSUE MANIFEST
# ===================================================================
manifest = pd.DataFrame(ISSUES, columns=[
    "Table", "Column", "IssueType", "AffectedRowIdentifier", "ExpectedValue",
    "ActualValue", "Severity", "Reason", "ExpectedResolution"])
manifest = manifest.sort_values(["Table", "Column", "IssueType", "AffectedRowIdentifier"])
manifest = manifest.reset_index(drop=True)

summary = (manifest.groupby(["Table", "Column", "IssueType", "Severity"])
           .size().reset_index(name="RowCount")
           .sort_values(["Table", "Column", "IssueType"]).reset_index(drop=True))

with pd.ExcelWriter(DOCS / "Issue_Manifest.xlsx", engine="openpyxl") as xl:
    summary.to_excel(xl, sheet_name="Summary", index=False)
    manifest.to_excel(xl, sheet_name="Issues", index=False)
manifest.to_csv(DOCS / "Issue_Manifest.csv", index=False, encoding="utf-8")


# ===================================================================
# 11. DATA DICTIONARY
# ===================================================================
DD = [
    # Table, Column, DataType, BusinessMeaning, PK, FK, ExpectedValues,
    # ExpectedRelationship, IntentionalDataQualityIssue, ExpectedCleaningAction
    ("Fact_Sales", "OrderID", "Text", "Order header identifier; repeats across the lines of one order", "No", "No", "ORD-YYYY-NNNNNN", "Degenerate dimension - keep in the fact table", "None", "None"),
    ("Fact_Sales", "OrderLineID", "Text", "Unique identifier of a single order line - the grain of the fact table", "Yes", "No", "OrderID-NN, unique", "None", "None", "Verify uniqueness during profiling"),
    ("Fact_Sales", "OrderDate", "Date", "Date the order was placed", "No", "Yes", "2022-01-01 to 2025-12-31", "Dim_Date[Date] 1:* Fact_Sales[OrderDate]", "~1% written in DD/MM/YYYY, MM/DD/YYYY, DD-MMM-YYYY or YYYY/MM/DD", "Convert with an explicit locale; slash formats only use day > 12 so they are unambiguous"),
    ("Fact_Sales", "CustomerID", "Text", "Customer who placed the order", "No", "Yes", "Must exist in Dim_Customer", "Dim_Customer[CustomerID] 1:* Fact_Sales[CustomerID]", "15 orphan rows using 6 IDs absent from Dim_Customer", "Validate referential integrity; add an Unknown member or exclude"),
    ("Fact_Sales", "ProductID", "Text", "Product sold on the line", "No", "Yes", "Must exist in Dim_Product", "Dim_Product[ProductID] 1:* Fact_Sales[ProductID]", "15 orphan rows using 6 IDs absent from Dim_Product", "Validate referential integrity; add an Unknown member or exclude"),
    ("Fact_Sales", "RegionID", "Text", "Ship-to region of the order", "No", "Yes", "Must exist in Dim_Region", "Dim_Region[RegionID] 1:* Fact_Sales[RegionID]", "4 orphan rows using R901/R902", "Map to a current region or add an Unknown member"),
    ("Fact_Sales", "ChannelID", "Text", "Sales channel the order came through", "No", "Yes", "CH01-CH04", "Dim_Channel[ChannelID] 1:* Fact_Sales[ChannelID]", "None", "None"),
    ("Fact_Sales", "Quantity", "Whole Number", "Units sold on the line", "No", "No", "Mostly 1-20; occasional 21-50; rare 51-200", "None", "8 zero and 8 negative values", "Flag as anomalies; exclude or treat negatives as credit notes"),
    ("Fact_Sales", "UnitPrice", "Decimal Number", "Realised price per unit before discount, INR", "No", "No", "> 0", "None", "None", "Convert to Decimal Number"),
    ("Fact_Sales", "DiscountPercent", "Decimal Number", "Line discount as a fraction (0.25 = 25%)", "No", "No", "0.00 - 0.40", "None", "8 invalid values above 1.00", "Filter or cap; do not assume SalesAmount was recalculated"),
    ("Fact_Sales", "SalesAmount", "Decimal Number", "Net line revenue after discount, INR", "No", "No", "Quantity * UnitPrice * (1 - DiscountPercent)", "None", "700 rows breach the pricing formula (~0.4%)", "Add a validation column and quarantine the mismatches"),
    ("Fact_Sales", "CostAmount", "Decimal Number", "Landed cost of the line, INR", "No", "No", "~ Quantity * StandardCost", "None", "None", "Convert to Decimal Number"),
    ("Fact_Sales", "ProfitAmount", "Decimal Number", "Line profit, INR. Negative profit is legitimate", "No", "No", "SalesAmount - CostAmount", "None", "350 rows breach the profit formula (~0.2%)", "Recompute or quarantine; never treat negative profit as an error"),
    ("Fact_Sales", "PaymentMethod", "Text", "Tender type used", "No", "No", "Credit Card, Debit Card, UPI, Cash, Net Banking, Wallet", "None", "~1% missing or placeholder; ~1% casing/whitespace variants", "Trim, standardise case, replace placeholders with null"),
    ("Fact_Sales", "OrderStatus", "Text", "Lifecycle state of the order", "No", "No", "Completed (~93%), Returned (~4%), Cancelled (~3%)", "None", "~1% casing/whitespace variants", "Trim and map to the canonical three values"),
    ("Fact_Sales", "ReturnFlag", "Boolean", "TRUE when the line was returned", "No", "No", "TRUE / FALSE, consistent with OrderStatus", "None", "12 rows contradict OrderStatus", "Reconcile against OrderStatus, which is the system of record"),
    ("Fact_Sales", "ShippingDays", "Text (clean to Whole Number)", "Days from order to delivery", "No", "No", "Numeric text, typically 1-14", "None", "~1% blank, ~1% '-', ~1% N/A / NA / ? / unknown / Unknown", "Replace placeholders with null, then convert to nullable Whole Number"),

    ("Dim_Customer", "CustomerID", "Text", "Customer identifier", "Yes", "No", "Cnnnnn, unique", "Dim_Customer 1:* Fact_Sales", "10 duplicate keys: 7 identical, 3 conflicting", "Remove identical duplicates; apply a survivorship rule to the conflicting ones"),
    ("Dim_Customer", "CustomerName", "Text", "Customer full name", "No", "No", "Free text", "None", "~0.3% missing; ~1% padded with whitespace", "Trim; replace placeholders with null"),
    ("Dim_Customer", "Gender", "Text", "Customer gender", "No", "No", "Male, Female", "None", "~0.3% missing; ~1.5% written as male/MALE/M/m/female/FEMALE/F/f", "Trim, upper-case the first letter, map M/F to Male/Female"),
    ("Dim_Customer", "DateOfBirth", "Date", "Date of birth", "No", "No", "ISO yyyy-mm-dd", "None", "None", "Convert to Date"),
    ("Dim_Customer", "Age", "Whole Number", "Age as at 2025-12-31", "No", "No", "18-78", "None", "5 impossible values (0, negative, above 120)", "Recompute from DateOfBirth"),
    ("Dim_Customer", "AgeGroup", "Text", "Age band", "No", "No", "18-24, 25-34, 35-44, 45-54, 55-64, 65+", "None", "~0.3% missing", "Rebuild the band from Age rather than dropping the row"),
    ("Dim_Customer", "Segment", "Text", "Commercial segment", "No", "No", "Consumer, Small Business, Corporate, Enterprise", "None", "~1.5% casing/whitespace variants", "Trim and standardise case"),
    ("Dim_Customer", "JoinDate", "Date", "Date the customer was first registered; may pre-date 2022", "No", "No", "ISO yyyy-mm-dd", "None", "~0.3% missing", "Replace placeholders with null, then convert to Date"),
    ("Dim_Customer", "City", "Text", "Home city; agrees with RegionID", "No", "No", "Indian city names", "None", "~0.2% missing; ~1.2% padded", "Trim; recover blanks by joining RegionID to Dim_Region"),
    ("Dim_Customer", "State", "Text", "Home state; agrees with RegionID", "No", "No", "Indian states and union territories", "None", "~0.2% missing; ~1% padded", "Trim; recover blanks by joining RegionID to Dim_Region"),
    ("Dim_Customer", "RegionID", "Text", "Home region of the customer", "No", "Yes", "Must exist in Dim_Region", "Dim_Region[RegionID] 1:* Dim_Customer[RegionID] - second path, keep inactive", "None", "Leave the relationship inactive to avoid model ambiguity"),
    ("Dim_Customer", "CustomerStatus", "Text", "Lifecycle state of the customer", "No", "No", "Active, Dormant, Churned", "None", "None", "None"),

    ("Dim_Product", "ProductID", "Text", "Product identifier", "Yes", "No", "Pnnnnn, unique", "Dim_Product 1:* Fact_Sales", "5 duplicate keys: 3 identical, 2 conflicting", "Remove identical duplicates; apply a survivorship rule to the conflicting ones"),
    ("Dim_Product", "ProductName", "Text", "Product description", "No", "No", "Brand SubCategory Model Number", "None", "None", "None"),
    ("Dim_Product", "Category", "Text", "Merchandise category", "No", "No", "Technology, Furniture, Office Supplies, Appliances, Accessories", "None", "~1.5% casing/whitespace variants", "Trim and standardise case"),
    ("Dim_Product", "SubCategory", "Text", "Merchandise sub-category; always valid for its category", "No", "No", "5-6 sub-categories per category", "None", "~1.2% padded with whitespace", "Trim"),
    ("Dim_Product", "Brand", "Text", "Manufacturer brand", "No", "No", "Category-appropriate brand names", "None", "~0.35% missing; ~1.2% padded", "Trim; replace placeholders with null"),
    ("Dim_Product", "LaunchDate", "Date", "Market availability date; 35% pre-date 2022", "No", "No", "ISO yyyy-mm-dd", "None", "~0.35% missing", "Replace placeholders with null, then convert to Date"),
    ("Dim_Product", "ProductStatus", "Text", "Lifecycle state; drives discount depth", "No", "No", "Active, New, Clearance, Discontinued", "None", "None", "None"),
    ("Dim_Product", "StandardCost", "Decimal Number", "Unit landed cost, INR - the basis for CostAmount", "No", "No", "> 0 and normally < ListPrice", "None", "5 SKUs priced below cost", "Confirm with merchandising; keep if genuinely a loss leader"),
    ("Dim_Product", "ListPrice", "Decimal Number", "Catalogue price, INR - the basis for UnitPrice", "No", "No", "> 0", "None", "None", "Convert to Decimal Number"),

    ("Dim_Region", "RegionID", "Text", "Region identifier", "Yes", "No", "Rnnn, unique", "Dim_Region 1:* Fact_Sales / Dim_Customer / Dim_UserRegion", "None - this table is 100% clean", "None"),
    ("Dim_Region", "Region", "Text", "Sales region; 10 regions", "No", "No", "e.g. Mumbai Metro, Delhi NCR", "Hierarchy level 3", "None", "None"),
    ("Dim_Region", "Zone", "Text", "Zone above the region", "No", "No", "North, South, East, West, Central", "Hierarchy level 2", "None", "None"),
    ("Dim_Region", "State", "Text", "Indian state or union territory", "No", "No", "27 values", "Hierarchy level 4", "None", "None"),
    ("Dim_Region", "City", "Text", "City - the grain of this dimension", "No", "No", "90 values", "Hierarchy level 5", "None", "None"),
    ("Dim_Region", "Country", "Text", "Country", "No", "No", "India", "Hierarchy level 1", "None", "None"),

    ("Dim_Date", "Date", "Date", "Calendar date - one row per day, no gaps", "Yes", "No", "2022-01-01 to 2025-12-31", "Dim_Date 1:* Fact_Sales[OrderDate]", "None - 100% clean", "Mark as the model date table"),
    ("Dim_Date", "Year", "Whole Number", "Calendar year", "No", "No", "2022-2025", "None", "None", "None"),
    ("Dim_Date", "Quarter", "Text", "Quarter label", "No", "No", "Q1-Q4", "None", "None", "Sort by QuarterNumber"),
    ("Dim_Date", "QuarterNumber", "Whole Number", "Quarter number", "No", "No", "1-4", "None", "None", "Use as the sort column for Quarter"),
    ("Dim_Date", "Month", "Text", "Full month name", "No", "No", "January-December", "None", "None", "Sort by MonthNumber"),
    ("Dim_Date", "MonthNumber", "Whole Number", "Month number", "No", "No", "1-12", "None", "None", "Use as the sort column for Month"),
    ("Dim_Date", "YearMonth", "Text", "Year and month key", "No", "No", "YYYY-MM", "None", "None", "Sorts correctly as text"),
    ("Dim_Date", "WeekNumber", "Whole Number", "ISO week number", "No", "No", "1-53", "None", "None", "ISO weeks: 1 Jan 2022 falls in week 52 of 2021 by design"),
    ("Dim_Date", "Day", "Whole Number", "Day of month", "No", "No", "1-31", "None", "None", "None"),
    ("Dim_Date", "DayName", "Text", "Weekday name", "No", "No", "Monday-Sunday", "None", "None", "Sort by DayOfWeekNumber"),
    ("Dim_Date", "DayOfWeekNumber", "Whole Number", "Weekday number, 1 = Monday", "No", "No", "1-7", "None", "None", "Use as the sort column for DayName"),
    ("Dim_Date", "IsWeekend", "Boolean", "TRUE on Saturday and Sunday", "No", "No", "TRUE / FALSE", "None", "None", "None"),
    ("Dim_Date", "IsHoliday", "Boolean", "TRUE on Indian national and major festival days", "No", "No", "TRUE / FALSE", "None", "None", "None"),

    ("Dim_Channel", "ChannelID", "Text", "Channel identifier", "Yes", "No", "CH01-CH04", "Dim_Channel 1:* Fact_Sales[ChannelID]", "None - 100% clean", "None"),
    ("Dim_Channel", "Channel", "Text", "Channel name", "No", "No", "Website, Mobile App, Retail Store, Marketplace", "None", "None", "None"),
    ("Dim_Channel", "ChannelType", "Text", "Online or offline grouping", "No", "No", "Online, Offline", "None", "None", "None"),

    ("Dim_UserRegion", "UserPrincipalName", "Text", "Login matched against USERPRINCIPALNAME() in an RLS role", "No", "No", "email address", "Filter table for dynamic RLS", "None - 100% valid", "None"),
    ("Dim_UserRegion", "UserName", "Text", "Display name of the user", "No", "No", "Free text", "None", "None", "None"),
    ("Dim_UserRegion", "RoleName", "Text", "Entitlement level", "No", "No", "National Head, Zone Manager, Regional Manager", "None", "None", "None"),
    ("Dim_UserRegion", "Zone", "Text", "Zone the row entitles", "No", "No", "North, South, East, West, Central", "None", "None", "None"),
    ("Dim_UserRegion", "Region", "Text", "Region the row entitles", "No", "No", "10 region names", "None", "None", "None"),
    ("Dim_UserRegion", "RegionID", "Text", "The entitled region", "No", "Yes", "Must exist in Dim_Region", "Dim_UserRegion[RegionID] *:1 Dim_Region[RegionID]", "None - every value is valid", "Set the cross-filter direction to Both so the role reaches Fact_Sales"),
]

dd_df = pd.DataFrame(DD, columns=[
    "Table", "Column", "DataType", "BusinessMeaning", "PrimaryKey", "ForeignKey",
    "ExpectedValues", "ExpectedRelationship", "IntentionalDataQualityIssue",
    "ExpectedCleaningAction"])

REL = pd.DataFrame([
    ("Dim_Date", "Date", "Fact_Sales", "OrderDate", "1:*", "Single", "Active", "Mark Dim_Date as the date table"),
    ("Dim_Customer", "CustomerID", "Fact_Sales", "CustomerID", "1:*", "Single", "Active", "Requires Dim_Customer to be deduplicated first"),
    ("Dim_Product", "ProductID", "Fact_Sales", "ProductID", "1:*", "Single", "Active", "Requires Dim_Product to be deduplicated first"),
    ("Dim_Region", "RegionID", "Fact_Sales", "RegionID", "1:*", "Single", "Active", "Geography hierarchy Country > Zone > Region > State > City"),
    ("Dim_Channel", "ChannelID", "Fact_Sales", "ChannelID", "1:*", "Single", "Active", "Channel attributes live here, not in the fact table"),
    ("Dim_Region", "RegionID", "Dim_UserRegion", "RegionID", "1:*", "Both", "Active", "Cross-filter Both so the RLS role propagates to Fact_Sales"),
    ("Dim_Region", "RegionID", "Dim_Customer", "RegionID", "1:*", "Single", "Inactive", "Second path to Dim_Region - keep inactive to avoid ambiguity"),
], columns=["FromTable", "FromColumn", "ToTable", "ToColumn", "Cardinality",
            "CrossFilter", "State", "Notes"])

with pd.ExcelWriter(DOCS / "Data_Dictionary.xlsx", engine="openpyxl") as xl:
    dd_df.to_excel(xl, sheet_name="Data Dictionary", index=False)
    REL.to_excel(xl, sheet_name="Relationships", index=False)
    summary.to_excel(xl, sheet_name="Issue Summary", index=False)

print(f"[write] manifest rows = {len(manifest):,}   dictionary rows = {len(dd_df)}")
print(f"[write] files -> {OUT}")
