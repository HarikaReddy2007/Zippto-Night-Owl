# Zippto Night Owl – Late-Night Delivery Profitability Analysis

## Project Overview

Zippto is a 10-minute grocery delivery platform that recently introduced late-night delivery services between 12:00 AM and 4:00 AM across four cities.

This project investigates whether late-night orders are financially profitable and evaluates the impact of a free-delivery experiment on customer ordering behaviour.

The analysis covers 16 weeks of transaction data and uses Python, SQL, statistical testing, and Streamlit to generate business insights and recommendations.

## Business Objective

**Are late-night orders making or losing money?**

The project aims to:
- Evaluate late-night order demand and profitability.
- Compare night and daytime customer behaviour.
- Analyse refunds, delivery performance, and repeat purchases.
- Identify the most loss-making city.
- Measure the impact of free delivery through an A/B experiment.
- Recommend actions to improve late-night unit economics.

## Tools and Technologies

- Python – Data cleaning and analysis
- Pandas & NumPy – Data manipulation
- Matplotlib & Seaborn – Data visualisation
- SciPy & Statsmodels – Statistical testing
- PostgreSQL – SQL-based business analysis
- Streamlit – Interactive dashboard
- Plotly – Interactive charts
- Jupyter Notebook – Analysis and documentation

## Project Structure

```text
Zippto-Night-Owl/
│
├── data/
│   ├── raw/
│   └── cleaned/
│
├── notebooks/
│   ├── 03_data_quality_report.ipynb
│   ├── 04_unit_economics_report.ipynb
│   └── 05_final_business_answers.ipynb
│
├── sql/
│   └── business_analysis_queries.sql
│
├── reports/
│   ├── M1_data_quality_report.csv
│   ├── M2_overall_unit_economics.csv
│   ├── M2_city_night_profitability.csv
│   ├── M3_final_business_answers.csv
│   ├── M6_CFO_Memo.md
│   └── M7_AI_Judgment.md
│
├── dashboard/
│
├── app.py
├── README.md
└── requirements.txt
```

## Data Cleaning and Preparation

The raw dataset contained approximately 340,249 order rows.

The cleaning process included:

- Removing duplicate order records.
- Excluding test, cancelled, and non-delivered orders from delivered-order analysis.
- Standardising city names.
- Converting UTC timestamps into Indian Standard Time (IST).
- Linking refund records to their original orders.
- Separating delivered transactions and refund transactions.
- Validating cleaned data for duplicate IDs and missing timestamps.

The final cleaned dataset contains 316,981 delivered orders and 10,005 unique refund records.

## Key Business Findings

| Metric | Result |
|---|---:|
| Delivered orders | 316,981 |
| Night order share since launch | 16.89% |
| Daytime AOV | ₹575.30 |
| Nighttime AOV | ₹475.08 |
| Daytime on-time delivery | 66.58% |
| Nighttime on-time delivery | 80.31% |
| Daytime contribution margin/order | ₹97.17 |
| Nighttime contribution margin/order | -₹21.52 |
| Night customer repeat rate | 85.72% |
| Night refund rate | 2.72% |

### City Profitability

Hyderabad has the lowest contribution margin per night order at -₹52.14, followed by Gurugram at -₹50.65.

Bengaluru has the closest-to-profitable night economics at -₹1.77 per order.

### Free-Delivery Experiment

The experiment compared users assigned to a control group and a free-delivery group.

Key findings:

- Night orders per assigned user increased by 14.85% in the free-delivery group.
- The increase in ordering frequency was statistically significant.
- Conversion increased by 0.35 percentage points, but this difference was not statistically significant.
- Variable contribution per order was ₹61.99 for control and ₹37.26 for free delivery.

The experiment indicates that free delivery can increase order frequency, but the additional orders do not automatically translate into better profitability.

## Business Recommendation

Zippto should continue evaluating late-night operations but should not scale the current model or introduce blanket free delivery without further optimisation.

Recommended actions:

1. Improve unit economics in Hyderabad and Gurugram.
2. Optimise rider and store operating costs.
3. Test targeted promotions instead of universal free delivery.
4. Monitor repeat customers and night-order frequency.
5. Track contribution margin alongside order growth.

## Interactive Dashboard

The Streamlit dashboard provides:
- Delivered orders and GMV.
- Average order value.
- Contribution margin.
- On-time delivery performance.
- Repeat customer metrics.
- City, week, hour, and experiment-group filters.
- Order-level drill-down.
- Experiment performance comparison.

## How to Run the Project

1. Clone the repository.

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
```

2. Navigate to the project folder.

```bash
cd Zippto-Night-Owl
```

3. Create and activate a virtual environment.

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

4. Install the required packages.

```bash
pip install -r requirements.txt
```

5. Launch the dashboard.

```bash
streamlit run app.py
```

## Conclusion

The analysis shows that late-night delivery has strong customer retention and relatively better on-time delivery performance, but the current operating model is not profitable.

The key business challenge is not simply increasing night orders; it is improving contribution margin while retaining customers.

This project demonstrates an end-to-end data analytics workflow, from data quality assessment and SQL analysis to experimentation, statistical validation, dashboarding, and business recommendations.