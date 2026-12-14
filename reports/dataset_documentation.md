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
- Original files are kept unchanged in `data/raw/`, which is read-only (`chmod -R a-w data/raw`).

## 4. Verified facts (from all 63 files)
- **63 files**, **9.30 GB** total (see `reports/file_manifest.csv`).
- Each file has **40 columns**: 39 features + `Label` (last column). All 63 headers are identical.
- **45,019,243 data rows** in total (45,019,234 with a label).
- **34 distinct labels**: 33 attack types + BENIGN, UPPERCASE, no stray spaces. Counts per label are in `reports/label_counts.csv`.
- BENIGN is about 2.3% of rows (1,051,373); attacks are about 97.7%.
- Class imbalance: largest class DDOS-ICMP_FLOOD (6,893,259 rows), smallest UPLOADING_ATTACK (1,196 rows), a ratio of about 5,800 to 1.
- All 39 features are numeric in every file; 9 hold only whole numbers (`reports/column_types_verified.csv`).

## 4b. Known data-quality issue: truncated files
- **Nine files end in the middle of a row**: Merged42, 44, 46, 47, 48, 49, 50, 51, 52. Their last line has fewer than 40 fields, and its Label is missing (9 rows in total).
- The files were downloaded twice and the two downloads are byte-identical (same SHA-256), so the server serves them in this form. We cannot obtain a different version.
- We do not know whether data beyond the cut-off point is missing. Merged51 (44 MB) and Merged52 (14 MB) are much smaller than the others, which is consistent with, but does not prove, lost data. See 4c.
- Raw files are NOT modified. The damaged last row of each file is handled in the cleaning stage (Stage 4) by a documented rule.

## 4c. Comparison with the paper's row counts
- Source: Table 3 of Neto et al. (Sensors 2023). Script: `src/data_exploration/05_compare_with_paper.py`; output: `reports/counts_vs_paper.csv`.
- 33 of 34 labels have 95.5% to 96.3% of the paper's rows, most at about 95.7%. Class proportions are therefore preserved, consistent with a random slice of shuffled data being absent. This is an inference.
- About 4.3% of rows are missing for 33 of the 34 labels compared with the paper (roughly 2 million rows if VulnerabilityScan had the same ratio). The cause is NOT established. The nine truncated files (4b) are one candidate; differences between the released files and the paper are another.

## 4d. What the features mean (from the paper) and how they behave
- Each row summarizes a window of packets, not a single packet: windows of 10 packets for some attacks and 100 for others, with values averaged. This explains why flag and protocol columns hold fractions.
- `Number` is the packet count of the window. The 670 rows with missing Std/Variance all have Number = 1 (a standard deviation of one value is undefined; this is our inference).
- The paper says rows with null features were removed, yet the released files still contain 670 rows with missing values and 991 with infinite Rate.
- The paper's Table 5 (feature statistics) does not reliably match these files (for example Header_Length, Tot sum, IAT and the count columns differ greatly), so we do not use it as a reference. Our own statistics are in `reports/descriptive_statistics.csv`.
- Full per-feature notes: `reports/feature_dictionary.md`.

## 4e. Duplicates, conflicts and window size (see `reports/eda_report.md` for detail)
- **Exact duplicates:** 24,013,505 rows (53.34%) repeat an earlier row with the same 39 features and the same label. Concentrated in flood classes (up to 72% of DDOS-ICMP_FLOOD).
- **Conflicts:** 13,776,438 rows (30.60%) have feature values that also appear under a different label. 99.75% of these come from six combinations of DoS/DDoS labels of the same flood type (TCP, UDP, SYN, SYN-ONYMOUSIP). A smaller cluster involves BENIGN with spoofing, recon and web labels.
- **Window size and `Number`:** 19 labels (all DDoS, DoS, Mirai) have 99.1% to 99.9% of rows at Number = 100; the other 15 have 99.9% to 100% at Number = 10. It is a dataset-construction artifact that could act as a shortcut for a model.
- **Redundant columns (verified on all rows):** IPv = LLC = 1 - ARP; AVG = Tot size; Variance = Std squared.
- **Invalid values:** 991 +inf in Rate; 670 rows with missing Std and Variance; 2 negative IAT rows. None is concentrated in any one class (at most 0.04% of a class).

## 5. Discrepancies found between documentation and the real files
| Documentation says | Real files show |
|---|---|
| The UNB web page lists 11 DDoS attack types | The data has 12 (DDOS-ICMP_FRAGMENTATION is not on the web page) |
| The UNB web page's feature table lists columns such as flow_duration, Srate, Drate, urg_count, Magnitue, Radius, Covariance, Weight | These columns are NOT in the merged files |
| The merged files contain Time_To_Live and IGMP | Time_To_Live is probably the paper's `Duration` (the paper describes `Duration` as Time-to-Live; both have max 255). IGMP is not in the paper's feature table |
| The paper's Table 4 lists 47 features (including a timestamp the authors removed) | The merged files have 39 features + Label |
| The paper's Table 5 gives statistics per feature | Several features differ greatly (Header_Length, Rate, Tot sum, IAT, count columns, Protocol Type has only whole numbers) |
| The paper's Table 3 sums to 46,686,579 rows | We count 45,019,234 labelled rows (see 4c) |
| The paper's Table 3 gives 37,382 rows for VulnerabilityScan | We count 357,583 (about 9.6 times). Every other class is at about 0.957 of the paper's count. The paper's Recon total (354,565) is built from the 37,382 figure, so this is either an error repeated in the paper or extra rows in the released files; cause not established |
| The paper says rows with null features were removed | 670 rows with missing values and 991 with infinite Rate remain |
| The dataset README text mentions 169 and 309 CSV files | MERGED_CSV has 63 files (confirmed) |
| Web folders use mixed case (e.g. DDoS-SYN_Flood) | Labels in the CSVs are UPPERCASE (DDOS-SYN_FLOOD) |
| Nine files should be complete | Nine files are truncated mid-row (see 4b) |

## 6. Files recorded (all in `reports/`)
- `file_manifest.csv`: name, size and SHA-256 hash of every raw file
- `label_counts.csv`: rows per label across all files
- `column_quality_by_file.csv`: redundant-column, infinite-value and missing-value checks per file
- `problem_rows_by_label.csv`: infinite-Rate and missing Std/Variance rows by label
- `counts_vs_paper.csv`: our label counts next to the paper's Table 3
- `negative_iat_by_label.csv`: negative IAT rows by label
- `column_types_verified.csv`: whether each column holds only whole numbers
- `duplicates_by_label.csv`: exact duplicates and conflicting rows per label
- `label_conflict_combinations.csv`: which labels share identical feature vectors
- `number_by_label.csv`: window size (Number) distribution per label
- `descriptive_statistics.csv`: count, mean, std, min, max per feature
- `eda_report.md`: the Stage 3 report; `feature_dictionary.md`: the Stage 2 feature list

## 7. Reproducing this work
Run from the project root, in this order (each reads `data/raw/` and writes to `reports/`):

    python src/data_exploration/01_build_manifest.py
    python src/data_exploration/02_check_schema.py
    python src/data_exploration/03_check_columns.py
    python src/data_exploration/04_inspect_problem_rows.py
    python src/data_exploration/05_compare_with_paper.py
    python src/data_exploration/06_verify_hypotheses.py
    python src/data_exploration/07_inspect_negative_values.py
    python src/data_exploration/08_verify_dtypes.py
    python src/data_exploration/09_duplicates_and_conflicts.py
    python src/data_exploration/10_label_conflict_combinations.py
    python src/data_exploration/11_number_by_label.py
    python src/data_exploration/12_descriptive_statistics.py
    python src/data_exploration/13_check_arp_relationship.py

Scripts 09 and 10 use about 2 GB of memory and several minutes. The raw data folder is read-only to prevent accidental changes.