# M7 – AI Judgment and Verification

## 1. Where AI Helped

AI tools were used as an assistance layer during the Zippto Night Owl analysis.

- Helped understand the business problem and break it into analytical questions.
- Assisted in writing and debugging Python and SQL queries.
- Helped identify data-quality issues such as duplicate order IDs, inconsistent city names and UTC timestamps.
- Assisted in structuring unit economics calculations and experiment analysis.
- Helped design the Streamlit dashboard and communicate business findings clearly.

## 2. How AI Outputs Were Verified

AI-generated suggestions and calculations were not accepted without validation.

- Compared Python analysis results with independently executed PostgreSQL queries.
- Verified the delivered order count against the cleaned dataset.
- Checked refund-to-order mappings using original order IDs.
- Verified timezone conversion from UTC to IST.
- Recalculated contribution margin using the supplied cost sheet.
- Validated experiment metrics using assigned-user counts, conversion rates and statistical tests.
- Checked dashboard metrics against the final analysis outputs.

## 3. One Mistake Caught During Verification

During the experiment analysis, it was important to distinguish between conversion rate and order frequency.

An increase in the number of orders does not automatically mean that more users converted.

The free-delivery group showed:
- A 14.85% statistically significant lift in night orders per assigned user.
- A conversion-rate increase of only 0.35 percentage points, which was not statistically significant.

Treating these two metrics as equivalent would have produced a misleading business conclusion.

## 4. Human Judgment and Accountability

AI was used to accelerate coding, debugging and interpretation. Final analytical decisions were based on the dataset, cost assumptions, executed SQL queries and statistical validation.

The final recommendation was made using verified business metrics rather than accepting AI-generated conclusions without checking them.