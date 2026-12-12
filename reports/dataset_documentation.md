# CICIoT2023 Dataset Documentation

## 1. Source
- **Dataset:** CICIoT2023, Canadian Institute for Cybersecurity (CIC), University of New Brunswick
- **Official page:** https://www.unb.ca/cic/datasets/iotdataset-2023.html
- **Download location:** https://cicresearch.ca/IOTDataset/CIC_IOT_Dataset2023/ (folder `CSV/MERGED_CSV`)
- **Download date:** 2026-12-12
- **Citation:** E. C. P. Neto, S. Dadkhah, R. Ferreira, A. Zohourian, R. Lu, A. A. Ghorbani. "CICIoT2023: A real-time dataset and benchmark for large-scale attacks in IoT environment." Sensors 2023, 23(13), 5941. https://www.mdpi.com/1424-8220/23/13/5941

## 2. What the dataset contains (per the official page and the paper)
- 33 attacks executed in an IoT topology of 105 devices, plus benign traffic
- 7 attack categories: DDoS, DoS, Recon, Web-based, Brute Force, Spoofing, Mirai
- Official directories: PCAP (raw captures), CSV (extracted features), Example (notebook), Supplementary material

## 3. Which files we use
- We use the `MERGED_CSV` set: files `Merged01.csv` ... `Merged63.csv`.
- The `CSV/CSV` folders (one per attack type) are not downloaded. The dataset README states
  that MERGED_CSV holds the same data, merged, shuffled and split into multiple files.
  We have not independently verified that claim.
- Original files are kept unchanged in `data/raw/`.

## 4. Verified facts (from all 63 files)
- **63 files** (`Merged01.csv` to `Merged63.csv`), **9.30 GB** total (see `reports/file_manifest.csv`).
- Each file has **40 columns**: 39 features + `Label` (last column). All 63 headers are identical.
- **45,019,243 data rows** in total (45,019,234 with a label).
- **34 distinct labels**: 33 attack types + BENIGN, UPPERCASE, no stray spaces. Counts per label are in `reports/label_counts.csv`.
- BENIGN is about 2.3% of rows (1,051,373); attacks are about 97.7%.
- Class imbalance: largest class DDOS-ICMP_FLOOD (6,893,259 rows), smallest UPLOADING_ATTACK (1,196 rows), a ratio of about 5,800 to 1.

## 4b. Known data-quality issue: truncated files
- **Nine files end in the middle of a row**: Merged42, 44, 46, 47, 48, 49, 50, 51, 52. Their last line has fewer than 40 fields, and its Label is missing (9 rows in total).
- The files were downloaded twice and the two downloads are byte-identical (same SHA-256), so the server serves them in this form. We cannot obtain a different version.
- We do not know whether data beyond the cut-off point is missing. Merged51 (44 MB) and Merged52 (14 MB) are much smaller than the others, which is consistent with, but does not prove, lost data. See 4c.
- Raw files are NOT modified. The damaged last row of each file is handled in the cleaning stage (Stage 4) by a documented rule.

## 4c. Comparison with the paper's row counts
- Source: Table 3 of Neto et al. (Sensors 2023). Script: `src/data_exploration/05_compare_with_paper.py`; output: `reports/counts_vs_paper.csv`.
- 33 of 34 labels have 95.5% to 96.3% of the paper's rows, most at about 95.7%. Class proportions are therefore preserved, consistent with a random slice of shuffled data being absent. This is an inference.
- Roughly 2 million rows (about 4.3%) are missing compared with the paper, assuming the VulnerabilityScan figure in the paper is a typo. The cause is NOT established. The nine truncated files (4b) are one candidate; differences between the released files and the paper are another.

## 4d. What the features mean (from the paper)
- Each row summarizes a window of packets, not a single packet: windows of 10 packets for some attacks and 100 for others, with values averaged. This explains why flag and protocol columns hold fractions.
- `Number` is the packet count of the window. The 670 rows with missing Std/Variance all have Number = 1 (a standard deviation of one value is undefined; this is our inference).
- The paper says rows with null features were removed, yet the released files still contain 670 rows with missing values and 991 with infinite Rate.
- OPEN QUESTION for EDA: because window size differs by attack group, `Number` may reveal the attack group. Not yet tested.

## 5. Discrepancies found between documentation and the real files
| Documentation says | Real files show |
|---|---|
| The UNB web page lists 11 DDoS attack types | The data has 12 (DDOS-ICMP_FRAGMENTATION is not on the web page) |
| The UNB web page's feature table lists columns such as flow_duration, Srate, Drate, urg_count, Magnitue, Radius, Covariance, Weight | These columns are NOT in the merged files |
| The merged files contain Time_To_Live and IGMP | Time_To_Live is probably the paper's `Duration` (the paper describes `Duration` as Time-to-Live; both have max 255). IGMP is not in the paper's feature table |
| The paper's Table 4 lists 47 features (including a timestamp the authors removed) | The merged files have 39 features + Label |
| The paper's Table 3 sums to 46,686,579 rows | We count 45,019,234 labelled rows (see 4c) |
| The paper's Table 3 gives 37,382 rows for VulnerabilityScan | We count 357,583. Every other class is at about 0.957 of the paper's count, so the paper's figure is probably a typo (a missing digit) |
| The dataset README text mentions 169 and 309 CSV files | MERGED_CSV has 63 files (confirmed) |
| Web folders use mixed case (e.g. DDoS-SYN_Flood) | Labels in the CSVs are UPPERCASE (DDOS-SYN_FLOOD) |
| Nine files should be complete | Nine files are truncated mid-row (see 4b) |

## 6. Files recorded
- `reports/file_manifest.csv`: name, size and SHA-256 hash of every raw file
- `reports/label_counts.csv`: rows per label across all files
- `reports/column_quality_by_file.csv`: redundant-column, infinite-value and missing-value checks per file
- `reports/problem_rows_by_label.csv`: infinite-Rate and missing Std/Variance rows by label
- `reports/counts_vs_paper.csv`: our label counts next to the paper's Table 3

## 7. Reproducing this step
    python src/data_exploration/01_build_manifest.py
    python src/data_exploration/02_check_schema.py
    python src/data_exploration/03_check_columns.py
    python src/data_exploration/04_inspect_problem_rows.py
    python src/data_exploration/05_compare_with_paper.py
Raw data folder is read-only (`chmod -R a-w data/raw`) to prevent accidental changes.