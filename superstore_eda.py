import os
import pandas as pd
import matplotlib.pyplot as plt

os.makedirs("charts", exist_ok=True)

print("STEP 1: LOAD AND INSPECT")
df = pd.read_excel("Sample Database.xlsx", sheet_name="Orders")
returns = pd.read_excel("Sample Database.xlsx", sheet_name="Returns")
print("Rows and columns:", df.shape)
print(df.dtypes)
print("Missing values:", df.isnull().sum().sum())
print("Duplicate rows:", df.duplicated().sum())

other_columns = [c for c in df.columns if c != "Row ID"]
print("Duplicates ignoring Row ID:", df.duplicated(subset=other_columns).sum())

print("\nSTEP 2: CLEAN")
df = df.drop_duplicates(subset=other_columns)
df["Postal Code"] = df["Postal Code"].astype(str).str.zfill(5)
df["Year"] = df["Order Date"].dt.year
df["Month"] = df["Order Date"].dt.month
df["Profit Margin %"] = df["Profit"] / df["Sales"] * 100
df["Returned"] = df["Order ID"].isin(returns["Order ID"])
bins = [-0.01, 0, 0.1, 0.2, 0.3, 0.4, 0.5, 1.0]
names = ["0%", "1-10%", "11-20%", "21-30%", "31-40%", "41-50%", ">50%"]
df["Discount Band"] = pd.cut(df["Discount"], bins=bins, labels=names)
df.to_csv("superstore_cleaned.csv", index=False)
print("Rows after cleaning:", len(df))

print("\nSTEP 3: SUMMARY STATISTICS")
print(df[["Sales", "Profit", "Quantity", "Discount"]].describe().round(2))
total_sales = df["Sales"].sum()
total_profit = df["Profit"].sum()
print("Total sales:", round(total_sales))
print("Total profit:", round(total_profit))
print("Overall margin %:", round(total_profit / total_sales * 100, 1))
losing = df[df["Profit"] < 0]
print("Loss-making lines %:", round(len(losing) / len(df) * 100, 1))
print("Total loss:", round(losing["Profit"].sum()))

plt.figure(figsize=(6, 4))
plt.hist(df["Sales"].clip(upper=1000), bins=40, color="steelblue")
plt.title("Sales per order line (capped at $1,000)")
plt.xlabel("Sales ($)")
plt.ylabel("Number of order lines")
plt.savefig("charts/1_sales_distribution.png", bbox_inches="tight")
plt.close()

print("\nSTEP 4: SALES AND PROFIT BY GROUP")
for column in ["Region", "Category", "Segment"]:
    table = df.groupby(column)[["Sales", "Profit"]].sum()
    table["Margin %"] = table["Profit"] / table["Sales"] * 100
    print(table.round(1))
    table[["Sales", "Profit"]].plot(kind="bar", figsize=(6, 4))
    plt.title("Sales and profit by " + column)
    plt.ylabel("Amount ($)")
    plt.xticks(rotation=0)
    plt.savefig("charts/2_by_" + column.lower() + ".png", bbox_inches="tight")
    plt.close()

sub = df.groupby("Sub-Category")[["Sales", "Profit"]].sum()
sub["Margin %"] = sub["Profit"] / sub["Sales"] * 100
sub = sub.sort_values("Profit")
print(sub.round(1))
colors = ["red" if p < 0 else "steelblue" for p in sub["Profit"]]
plt.figure(figsize=(7, 5))
plt.barh(sub.index, sub["Profit"], color=colors)
plt.title("Total profit by sub-category")
plt.xlabel("Profit ($)")
plt.savefig("charts/3_subcategory_profit.png", bbox_inches="tight")
plt.close()

print("\nSTEP 5: DISCOUNTS AND PROFIT")
bands = df.groupby("Discount Band", observed=True)[["Sales", "Profit"]].sum()
bands["Margin %"] = bands["Profit"] / bands["Sales"] * 100
print(bands.round(1))
plt.figure(figsize=(6, 4))
plt.bar(bands.index.astype(str), bands["Margin %"], color="steelblue")
plt.axhline(0, color="black")
plt.title("Profit margin by discount band")
plt.xlabel("Discount band")
plt.ylabel("Profit margin (%)")
plt.savefig("charts/4_discount_margin.png", bbox_inches="tight")
plt.close()

high = df[df["Discount"] > 0.2]
low = df[df["Discount"] <= 0.2]
print("Lines with discount over 20%:", len(high))
print("Their profit:", round(high["Profit"].sum()))
print("Profit of all other lines:", round(low["Profit"].sum()))
print("Correlation of discount and profit:", round(df["Discount"].corr(df["Profit"]), 2))

print("\nSTEP 6: TRENDS OVER TIME")
yearly = df.groupby("Year")[["Sales", "Profit"]].sum()
yearly["Margin %"] = yearly["Profit"] / yearly["Sales"] * 100
print(yearly.round(1))
yearly[["Sales", "Profit"]].plot(kind="line", marker="o", figsize=(6, 4))
plt.title("Yearly sales and profit")
plt.ylabel("Amount ($)")
plt.savefig("charts/5_yearly.png", bbox_inches="tight")
plt.close()

monthly = df.groupby("Month")["Sales"].sum()
plt.figure(figsize=(6, 4))
plt.bar(monthly.index, monthly.values, color="steelblue")
plt.title("Total sales by calendar month")
plt.xlabel("Month")
plt.ylabel("Sales ($)")
plt.savefig("charts/6_monthly.png", bbox_inches="tight")
plt.close()
busy = df[df["Month"].isin([9, 11, 12])]["Sales"].sum()
print("Share of sales in Sep, Nov, Dec %:", round(busy / total_sales * 100, 1))

print("\nSTEP 7: UNEXPECTED RESULT - CENTRAL REGION")
central = df[df["Region"] == "Central"]
states = central.groupby("State").agg(
    Sales=("Sales", "sum"),
    Profit=("Profit", "sum"),
    AvgDiscount=("Discount", "mean"),
).sort_values("Profit")
print(states.round(2))

colors = ["red" if p < 0 else "steelblue" for p in states["Profit"]]
plt.figure(figsize=(7, 5))
plt.barh(states.index, states["Profit"], color=colors)
plt.title("Central region: profit by state")
plt.xlabel("Profit ($)")
plt.savefig("charts/7_central_states.png", bbox_inches="tight")
plt.close()

tx_il = central[central["State"].isin(["Texas", "Illinois"])]
others = central[~central["State"].isin(["Texas", "Illinois"])]
print("Texas + Illinois profit:", round(tx_il["Profit"].sum()))
print("Texas + Illinois average discount:", round(tx_il["Discount"].mean() * 100), "%")
print("Texas + Illinois lowest discount:", tx_il["Discount"].min())
print("Other Central states profit:", round(others["Profit"].sum()))
print("Other Central states average discount:", round(others["Discount"].mean() * 100, 1), "%")

print("\nBiggest profits:")
print(df.nlargest(3, "Profit")[["Product Name", "Sales", "Discount", "Profit"]])
print("Biggest losses:")
print(df.nsmallest(3, "Profit")[["Product Name", "Sales", "Discount", "Profit"]])
