# Retail Customer Retention, CLV & Churn Intelligence (Olist E-Commerce)

An end-to-end customer analytics and predictive retention pipeline built on **MS SQL Server (T-SQL)**, **Python (`scikit-learn`, `pandas`)**, and **Streamlit**, modeling **94,990 unique customers** and **R$ 15.74M** in delivered e-commerce revenue.

---

## 1. Executive Summary & Business Recommendations

Across 99,441 total orders, Olist exhibits a **3.04% repeat buyer rate**—meaning **96.96% of shoppers churn after a single purchase**. Rather than running blanket discount campaigns across all users, segmentation and leak-free Random Forest churn scoring isolate a targeted **16,514-customer high-value at-risk cohort** (`churn_probability >= 0.50`, `historical_clv >= R$ 150`) representing **R$ 5.53M** in at-risk revenue.

### Recommended Actions for Leadership
1. **Target High-Value First-Time Buyers Within 30 Days of Delivery (Marketing & CRM)**
   * **Finding:** *At-Risk High-Value One-Timers* are the #1 revenue segment (**R$ 5.87M** total revenue; **R$ 265.35** average order value) despite maintaining a strong **4.06 / 5.00** average review score. They are not leaving due to dissatisfaction—they simply lack a post-purchase re-engagement trigger.
   * **Action & ROI Math:** Deploy a targeted **R$ 20 win-back voucher** to the **16,514 high-CLV at-risk buyers** (campaign cost: **R$ 330,280**). At a conservative **8% conversion rate** (**1,321 recovered buyers** at an average basket of R$ 334.70), the campaign generates **~R$ 111,857 in net profit** after voucher costs.
2. **Protect Margins on Installment-Heavy Cohorts (Finance & Merchandising)**
   * **Finding:** *Installment / Voucher Driven* shoppers represent **20.08% of the customer base** (**19,071 buyers**, **R$ 3.76M** revenue), and installment count (`avg_installments`) is the #2 behavioral predictor of churn.
   * **Action:** Reserve 0% interest 6–12 month installment plans for baskets above **R$ 200** while offering instant PIX/debit discounts on lower-ticket items to reduce credit processing overhead.
3. **Adjust Retention Incentives During Currency Devaluation Windows (Macro Strategy)**
   * **Finding:** Joining Central Bank of Brazil macroeconomic indicators revealed that BRL/USD exchange rate fluctuations (rising from ~3.20 to 4.11 in mid-2018) and monthly IPCA inflation correlate strongly with first-order churn sensitivity.
   * **Action:** Trigger automated free-shipping thresholds during high-inflation quarters to offset price sensitivity without eroding unit margins.

---

## 2. Architecture & Engineering Workflow

```text
[9 Raw Olist CSVs] ──► [Python Ingestion] ──► [MS SQL Server: OlistRetailDW]
                                                      │
[Brazil Macro Data] ──► [Enrichment Script] ──────────┤
                                                      ▼
                                        [T-SQL Cleaning & RFM Views]
                                                      │
                                                      ▼
                                     [Leak-Free Random Forest Model]
                                                      │
                                                      ▼
                                   [Interactive Streamlit Retention App]