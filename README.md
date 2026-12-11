<div align="center">

# 🛒 Retail Customer Retention, CLV & Churn Intelligence

### End-to-end customer analytics on 1.5M+ rows of Olist e-commerce data

![SQL Server](https://img.shields.io/badge/MS%20SQL%20Server-T--SQL-CC2927?logo=microsoftsqlserver&logoColor=white)
![Python](https://img.shields.io/badge/Python-pandas%20%7C%20scikit--learn-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Visualization-3F4F75?logo=plotly&logoColor=white)

**[🚀 Live Interactive Dashboard](https://olist-retail-retention.streamlit.app/)** · **[📂 SQL Scripts](./sql)** · **[🐍 Python Pipeline](./src)**

</div>

---

## 📌 TL;DR

| | |
|---|---|
| **Problem** | 96.96% of Olist customers never buy a second time |
| **Solution** | SQL-based RFM segmentation + leak-free churn model + ROI win-back simulator |
| **Scale** | 1.5M+ raw rows · 9 relational tables · 94,990 active customers · R$ 15.74M delivered revenue |
| **Key finding** | *At-Risk High-Value One-Timers* are the #1 revenue segment (**R$ 5.87M**) and are satisfied (4.06/5 review) — they just lack a reason to return |
| **Recommendation** | Targeted R$ 20 voucher to 16,514 high-value at-risk buyers → ~**R$ 111.9K net gain** (illustrative 8% conversion) |
| **Model** | Balanced Random Forest, **0.6746 ROC-AUC**, using only first-order signals (usable on Day 1) |

---

## 📑 Table of Contents

1. [Business Problem](#1-business-problem)
2. [Executive Recommendations](#2-executive-recommendations)
3. [Architecture & Tech Stack](#3-architecture--tech-stack)
4. [Data Quality & Engineering Safeguards](#4-data-quality--engineering-safeguards)
5. [Segmentation & Model Results](#5-segmentation--model-results)
6. [Limitations & Next Steps](#6-limitations--next-steps)
7. [Repository Structure](#7-repository-structure)
8. [Run It Locally](#8-run-it-locally)

---

## 1. Business Problem

Across 99,441 orders, Olist has a **3.04% repeat-buyer rate** — **96.96% of customers churn after one purchase.** Instead of blanket discounts that erode margin, this project answers three stakeholder questions:

| Stakeholder | Question |
|---|---|
| 📣 **Marketing & CRM** | Which high-value one-time buyers are most likely to churn, and what is the return on a targeted win-back voucher? |
| 💰 **Finance & Merchandising** | How reliant is revenue on credit-card installments and vouchers, and how can payment incentives protect margin? |
| 🧭 **Executive Strategy** | How do macro shifts (currency devaluation, inflation) affect first-order conversion and repeat retention? |

---

## 2. Executive Recommendations

### 1️⃣ Launch a 30-day post-delivery win-back campaign *(Marketing & CRM)*

- **Insight:** *At-Risk High-Value One-Timers* are the #1 revenue segment — **R$ 5,866,879** from 22,110 customers (**R$ 265.35** avg CLV) with a strong **4.06 / 5** review score. They aren't unhappy; they lack a structured second-purchase trigger.
- **Action:** Target the **16,514** buyers with `churn_probability ≥ 0.50` and `historical_clv ≥ R$ 150` with a **R$ 20 voucher**.

| Campaign Math (illustrative) | Value |
|---|---:|
| Targeted customers | 16,514 |
| Voucher cost (16,514 × R$ 20) | R$ 330,280 |
| Assumed conversion rate | 8% |
| Recovered buyers | 1,321 |
| Avg basket value | R$ 334.70 |
| **Net revenue gain after voucher cost** | **≈ R$ 111,857** |

> 💡 The Streamlit app includes an interactive simulator so stakeholders can change voucher value, conversion rate and churn threshold.

### 2️⃣ Optimize installment thresholds to protect margins *(Finance & Merchandising)*

- **Insight:** *Installment / Voucher Driven* shoppers are **20.08%** of customers (19,071 buyers, **R$ 3.76M** revenue), and `avg_installments` is the **#2 churn predictor** (importance 0.2330).
- **Action:** Restrict 0%-interest 6–12 month installments to baskets **above R$ 200**; offer instant PIX/debit incentives on smaller orders to cut financing fees.

### 3️⃣ Use dynamic shipping thresholds in high-inflation windows *(Macro Strategy)*

- **Insight:** After joining Central Bank of Brazil data to order timestamps, BRL/USD (≈3.20 → 4.11 in mid-2018) and monthly IPCA inflation emerged as top-ranked features for first-order churn (see [caveat](#6-limitations--next-steps)).
- **Action:** Trigger free-shipping thresholds in high-inflation months to offset price sensitivity without cutting item prices.

---

## 3. Architecture & Tech Stack

```mermaid
flowchart TD
    A[9 Raw Olist CSVs] --> B[Python Ingestion]
    B --> C[(MS SQL Server<br/>OlistRetailDW)]
    D[Brazil Macro Data<br/>BRL/USD + IPCA] --> E[Enrichment Script]
    E --> C
    C --> F[T-SQL Cleaning & RFM Views]
    F --> G[Leak-Free Random Forest]
    G --> H[Streamlit Retention App<br/>+ ROI Simulator]
```

| Layer | Tools |
|---|---|
| **Database & Engineering** | MS SQL Server (T-SQL), CTEs, window functions (`ROW_NUMBER`, `NTILE`), `pyodbc`, `sqlalchemy` |
| **Machine Learning** | Python 3.14, `pandas`, `scikit-learn` (Balanced Random Forest) |
| **Visualization & Deployment** | `streamlit`, `plotly`, `pyarrow` (Parquet snapshot fallback for cloud hosting) |

---

## 4. Data Quality & Engineering Safeguards

Raw tables were audited in SQL Server ([`sql/02_data_quality_audit.sql`](./sql/02_data_quality_audit.sql)) *before* any modeling, to prevent silent metric distortion.

| Safeguard | What was done | Why it matters |
|---|---|---|
| **Identity resolution** | Collapsed 99,441 `customer_id`s → **96,096** unique humans (`customer_unique_id`), **94,990** active | Grouping by `customer_id` falsely shows a **0% repeat rate** |
| **Order status filtering** | Excluded 625 canceled (0.63%) and 609 unavailable (0.61%) orders | CLV reflects completed demand (96,478 delivered; 97.02%) |
| **Join row-explosion** | Pre-aggregated line items (`OrderFinancials` CTE) and removed **814 duplicate reviews** (`DeduplicatedReviews` CTE) before joining | Prevents inflated revenue |
| **Geolocation & catalog cleanup** | Reduced 1,000,163 geolocation rows to 1 lat/long per ZIP prefix; coalesced 610 uncategorized products + 13 untranslated categories | No revenue rows dropped |
| **Target-leakage removal** | Lifetime item counts gave an artificial **0.9844 ROC-AUC**. Restricting features to the first order via `ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp)` gave a realistic **0.6746** | Model is deployable at the moment of first purchase |

---

## 5. Segmentation & Model Results

### Customer Segments &nbsp;·&nbsp; `dbo.vw_customer_rfm_features`

| Segment | Customers | Share | Revenue (R$) | Avg CLV (R$) | Avg Review |
|---|---:|---:|---:|---:|---:|
| 🔴 At-Risk High-Value One-Timers | 22,110 | 23.28% | 5,866,879 | 265.35 | 4.06 |
| 🟠 Installment / Voucher Driven | 19,071 | 20.08% | 3,756,516 | 196.98 | 4.07 |
| ⚪ Standard One-Time Buyers | 34,871 | 36.71% | 3,175,440 | 91.06 | 4.09 |
| 🟢 Recent New Buyers | 16,050 | 16.90% | 2,046,433 | 127.50 | 4.29 |
| 🏆 Loyal Repeat Champions | 1,581 | 1.66% | 496,717 | 314.18 | 4.19 |
| 🟡 At-Risk Repeat Buyers | 1,307 | 1.38% | 393,541 | 301.10 | 4.14 |

### Top First-Order Drivers of Churn &nbsp;·&nbsp; Random Forest, ROC-AUC **0.6746**

| Rank | Feature | Description | Importance |
|:--:|---|---|---:|
| 1 | `first_order_brl_usd` | BRL/USD rate at purchase | 0.3790 |
| 2 | `avg_installments` | Credit installment count | 0.2330 |
| 3 | `first_order_inflation` | Monthly IPCA inflation % | 0.0960 |
| 4 | `voucher_payments_count` | Promo voucher usage | 0.0922 |
| 5 | `first_order_value` | Initial basket spend | 0.0805 |
| 6 | `first_order_items` | Initial basket item count | 0.0580 |
| 7 | `first_order_delay_days` | Delivery delay vs. estimate | 0.0477 |
| 8 | `first_order_review_score` | Initial satisfaction score | 0.0136 |

---

## 6. Limitations & Next Steps

Being upfront about what the analysis can and cannot claim:

- **Macro features may proxy for time.** The dataset spans a short window, so `first_order_brl_usd` can partly capture *when* a customer joined (later cohorts have less time to repurchase) rather than a true price-sensitivity effect. Treat macro findings as correlational.
- **Modest predictive power.** A 0.6746 ROC-AUC is realistic for first-order-only features, but it is a ranking aid, not a precise predictor.
- **ROI is illustrative.** The 8% conversion rate is an assumption; "net revenue gain" is revenue minus voucher cost, not profit (COGS and shipping excluded).

**Next steps:** run an A/B test to measure true voucher lift · add a time-based train/test split · add product-category and seller features · move to uplift modeling to target persuadable customers.

---

## 7. Repository Structure

```text
olist-retail-analytics/
├── app.py                              # Streamlit dashboard & ROI simulator
├── requirements.txt                    # Python dependencies
├── .gitignore                          # Excludes raw CSVs, tracks Parquet snapshots
├── README.md
├── data/
│   └── processed/                      # Parquet snapshots for cloud deployment
│       ├── customer_churn_snapshot.parquet
│       └── monthly_macro_trends.parquet
├── sql/
│   ├── 01_create_tables.sql            # DDL for all 9 Olist tables
│   ├── 02_data_quality_audit.sql       # Duplicates, nulls & order-status audit
│   ├── 03_cleaning_views.sql           # Staging views (CTEs prevent row-explosion)
│   └── 04_rfm_clv_features.sql         # RFM scoring & segmentation views
└── src/
    ├── 01_load_to_sql.py               # CSV → SQL Server ingestion
    ├── 02_enrich_macro_data.py         # Central Bank of Brazil BRL/USD & IPCA enrichment
    ├── 03_churn_model.py               # Leak-free Random Forest training & SQL scoring
    └── 04_export_dashboard_snapshot.py # Parquet exporter for cloud hosting
```

---

## 8. Run It Locally

**Quick start (no database needed)** — the app falls back to the pre-computed Parquet snapshots in `data/processed/`:

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/olist-retail-analytics.git
cd olist-retail-analytics
pip install -r requirements.txt
streamlit run app.py
```

<details>
<summary><b>Optional: rebuild the full SQL Server pipeline from scratch</b></summary>

1. Download the 9 Olist CSVs from [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) into `data/`.
2. In SSMS, run in order: `sql/01_create_tables.sql` → `02_data_quality_audit.sql` → `03_cleaning_views.sql` → `04_rfm_clv_features.sql`.
3. Run in order: `src/01_load_to_sql.py` → `02_enrich_macro_data.py` → `03_churn_model.py` → `04_export_dashboard_snapshot.py`.

</details>

---

<div align="center">

**ADAEZE OWABOR** · [LinkedIn](https://linkedin.com/in/adaeze_owabor01) · [Portfolio](https://adaezeowabor.online/) · [Email](mailto:adaezeowabor01@gmail.com)

*Open to Data Analyst / Analytics Engineer / Data Scientist roles.*

</div>
