# Data Analysis Report (Stage 7)

Charts are in `outputs/figures/`, produced by `src/data_exploration/15_make_charts.py`.
Label and family charts use the full counts (`reports/cleaning_counts_by_label.csv`). Feature charts use a random 2% sample of the cleaned rows (414,021 rows, 20,981 of them Benign; seed 42). Descriptive analysis only: no model has been trained, and no chart shows feature importance.
This report describes the numbers behind each chart. "Inference" marks our interpretation, not a measurement.

| Figure | Content |
|---|---|
| fig01_label_distribution | Rows per label, before and after cleaning (log scale) |
| fig02_family_distribution | Rows per attack family |
| fig03_class_imbalance | Benign vs attack share; class sizes ranked |
| fig04_feature_distributions | Eight features, Benign vs Attack (sample) |
| fig05_correlation_heatmap | Pearson correlation of the 35 model-input features (sample) |
| fig06_number_by_family | Share of rows with Number = 100, per family (sample) |
| fig07_family_profile | Average feature value per family, each feature scaled 0-1 (sample) |

## 1. Label distribution (fig01)
- 34 labels. Largest: DDOS-ICMP_FLOOD with 1,893,531 rows after cleaning. Smallest: UPLOADING_ATTACK with 1,196 rows. Ratio about 1,580 to 1 (about 5,800 to 1 before cleaning).
- Cleaning removed mostly duplicates, and mostly from flood classes: DDOS-ICMP_FLOOD went from 6,893,259 to 1,893,531 rows. Rare classes lost almost nothing (UPLOADING_ATTACK, DDOS-SLOWLORIS and SQLINJECTION lost no duplicates).
- Why it matters: most labels have under 100,000 rows and ten have under 30,000, so any model sees far more flood examples than web or brute-force examples.

## 2. Attack families (fig02)
| Family | Labels | Rows after cleaning | Share |
|---|---|---|---|
| DDoS | 12 | 12,136,785 | 58.63% |
| DoS | 4 | 4,035,206 | 19.49% |
| Mirai | 3 | 2,354,321 | 11.37% |
| Benign | 1 | 1,047,237 | 5.06% |
| Recon | 5 | 655,410 | 3.17% |
| Spoofing | 2 | 435,864 | 2.11% |
| Web | 6 | 23,707 | 0.11% |
| BruteForce | 1 | 12,520 | 0.06% |

- DDoS, DoS and Mirai together are about 89% of all rows. The largest family is about 970 times the smallest (BruteForce).
- Share of each family's raw rows kept after cleaning (our arithmetic from `label_mapping.csv`): DDoS 37.3%, DoS 52.1%, Mirai 93.4%, Spoofing 93.5%, Recon 99.1%, Benign 99.6%, Web 99.6%, BruteForce 100%. Cleaning therefore pushed the data toward the minority families.

## 3. Class imbalance (fig03)
- Benign is 5.06% of the cleaned rows (2.3% before cleaning); attacks are about 95%. A model that predicted "attack" for everything would be right about 95% of the time, so plain accuracy is a weak measure here; per-class results matter (modelling choice for Student 2).
- The ranked class-size chart falls steeply: a few flood labels hold most rows and about a third of the labels have under 30,000 rows.

## 4. Benign vs attack traffic (fig04)
Medians over the sample (values are window averages, so they are not whole numbers):

| Feature | Attack | Benign |
|---|---|---|
| Rate | 13,495 | 170 |
| IAT | 0.0001 | 0.0067 |
| Tot sum | 6,014 | 2,491 |
| AVG (packet length) | 60.2 | 249.1 |
| Header_Length | 19.8 | 29.6 |
| Time_To_Live | 64 | 99.4 |
| Number | 100 | 10 |
| syn_flag_number | 0 | 0 |

- Attack windows have small packets (median average length 60 vs 249) sent at a much higher rate. The attack median is mostly the flood classes, which hold most of the attack rows, so it says little about web or brute-force attacks.
- Benign TTL values are higher, with a median of 99.4 vs 64. Inference: a different mix of devices and operating systems; not verified.
- `Number` differs sharply (100 vs 10): see section 6.
- The distributions of rates and times span many orders of magnitude, which is why the chart uses a log scale for Rate, IAT, Tot sum and AVG.

## 5. Correlations (fig05)
Top pairs (Pearson, sample):

| Pair | Correlation |
|---|---|
| fin_flag_number and fin_count | 0.997 |
| syn_flag_number and syn_count | 0.993 |
| rst_flag_number and rst_count | 0.989 |
| fin_count and rst_count | 0.952 |
| Max and Std | 0.923 |
| psh_flag_number and ack_count | 0.904 |
| Header_Length and TCP | 0.896 |
| ece_flag_number and cwr_flag_number | 0.861 |

Negative: TCP and UDP -0.63, Time_To_Live and Number -0.59, HTTPS and Number -0.56, Header_Length and ICMP -0.54. Full list: `reports/top_correlations.csv`.
- Each flag fraction is almost the same information as its count. These are strong correlations, not identical columns, so none was excluded. Linear models and neural networks can be unstable with such pairs; tree models are not much affected. Student 2 may decide to drop or combine them.
- Several features correlate with `Number` (Time_To_Live, HTTPS). This is consistent with the idea that other columns also carry the window-size signal (section 6), but it is a correlation in a sample, not a test of leakage.
- The correlations come from the whole row mix, which is dominated by flood classes, so they say little about rare classes.

## 6. Window size and the Number column (fig06)
- Share of sample rows with Number = 100: DDoS 99.8%, DoS 99.8%, Mirai 99.4%; Benign, Recon, Web, BruteForce and Spoofing 0.0% (the rest have Number = 10). This agrees with the full-data result in `reports/number_by_label.csv`.
- The window size was set by the dataset's authors per attack type, so `Number` almost separates the flood families from everything else without describing any traffic behaviour. This is why two feature sets exist (with and without `Number`, decision 3).
- Untested: whether Tot sum, the four count columns and other correlated features carry the same signal.

## 7. Family profile (fig07)
- Each cell is the family's mean of a feature, scaled 0 to 1 across families so features on different scales can be compared. The values are in `reports/family_feature_means.csv`.
- No interpretation is written here yet: the underlying numbers have not been reviewed.

## 8. What this means for modelling
1. Heavy imbalance (about 970 to 1 between families, about 1,580 to 1 between labels) and 6.23% of rows in label conflicts (`cleaning_report.md`, section 6) limit what any model can achieve; per-class metrics will matter more than accuracy.
2. Compare results with and without `Number`.
3. Strongly correlated feature pairs may matter for linear and neural models.
4. All figures come from the cleaned data (de-duplicated). Real traffic would contain many more repeated windows.