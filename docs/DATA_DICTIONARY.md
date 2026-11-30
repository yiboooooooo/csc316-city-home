# Data definitions and pipeline

Source snapshot: 2022. Country and city labels are preserved from the team data, with surrounding whitespace trimmed. City identity is the pair (country, city); same-name cities in different countries remain separate.

| Clean field | Source alias | Definition / unit |
|---|---|---|
| rent_c | x48 | Average monthly one-bedroom rent, city centre, USD |
| rent_o | x49 | Average monthly one-bedroom rent, outside centre, USD |
| price_m2_c | x52 | Average purchase price per square metre, centre, USD |
| price_m2_o | x53 | Average purchase price per square metre, outside centre, USD |
| salary | x54 | Average individual monthly net salary, USD |
| rent_burden | derived | 100 × rent_c / salary, percent |
| rent_outside_burden | derived | 100 × rent_o / salary, percent |
| purchase_multiple | derived | 90 × price_m2_c / (12 × salary), dimensionless multiple |
| rent_reduction_pct | derived | 100 × (1 − rent_o / rent_c), percent |
| lat, lon | GeoNames | Approximate city point (WGS84 degrees) from `data/reference/city_coords.csv`, used only for map placement |
| iso_n3 | GeoNames | ISO 3166-1 numeric country code, used to join cities to world-atlas country shapes (Kosovo = 000) |

The included kaggle_columns_2022.csv maps these aliases to the actual long CSV column names.

All derived city rows first require data_quality = 1. Each calculation additionally requires finite, strictly positive values for its own inputs. Missing/invalid inputs become null; the other valid measures remain available. Quality-filtered country+city pairs must be unique. No imputation, winsorization or outlier removal is applied. No extra geographic lookup is required because this prototype does not implement a map.

Country summaries use only cities complete on centre rent, centre price/m² and salary. Groups require n ≥ 10. For each measure, compute P10, P25, P50, P75 and P90 by linear interpolation; relative spread is P90/P10. P75/P25 is retained as a sensitivity measure. Both rent and purchase spreads use the identical city set in each country. An n=10 cutoff is a pragmatic coverage rule, not a claim of representativeness.

The prototype's individual-salary purchase multiple is NOT Numbeo's published household price-to-income index. Do not combine it with the 2026 Mid-Year index used in M2–M4. It is not a mortgage estimate, an investment recommendation or years of saving. Rental and purchase observations are not matched properties.
