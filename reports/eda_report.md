# EDA Report: CICIoT2023 (MERGED_CSV)

All numbers come from scripts in `src/data_exploration/` run over all 63 raw files. Rows with a missing Label (the nine cut-off rows) are excluded unless stated. Nothing in this report modified any raw file. "Inference" marks statements that are our interpretation, not a measurement.

## 1. Overview
| Item | Value | Source |
|---|---|---|
| Files | 63 (`Merged01.csv` to `Merged63.csv`), 9.30 GB | `file_manifest.csv` |
| Rows | 45,019,243 (45,019,234 with a label + 9 cut-off rows) | `02_check_schema.py` |
| Columns | 40 = 39 features + `Label` | `02_check_schema.py` |
| Distinct labels | 34 (BENIGN + 33 attacks), no spelling variants | `label_counts.csv` |
| Feature types | All 39 features numeric in every file; 9 hold only whole numbers | `column_types_verified.csv` |

## 2. Label distribution and class imbalance
- Full table: `label_counts.csv` (rows per label).
- BENIGN: 1,051,373 rows (about 2.3%). Attacks: about 97.7%.
- Largest class DDOS-ICMP_FLOOD: 6,893,259 rows. Smallest UPLOADING_ATTACK: 1,196 rows. Ratio about 5,800 to 1.
- Ten labels have more than 1.9 million rows each; ten have fewer than 30,000.
- What it means: a model trained on raw counts would mostly see DDoS/DoS floods. Rare classes (web attacks, brute force, ping sweep) will have very few examples after any train/test split.
- The 7-category grouping (DDoS, DoS, Recon, Web-based, Brute Force, Spoofing, Mirai) is not yet mapped to the 34 labels. That mapping is needed if the team chooses the 8-class setup.

## 3. Missing values
- 9 rows have no Label: the last line of Merged42, 44, 46, 47, 48, 49, 50, 51 and 52 is cut off mid-row (see section 10).
- 670 rows have missing Std AND Variance (always both). All of them have Number = 1. Inference: a standard deviation of a single value is undefined.
- No other column has missing values.

## 4. Infinite and invalid values
- 991 cells are +infinity, all in `Rate`. No -infinity anywhere. They occur in 26 of 34 labels, at most 0.04% of any class (`problem_rows_by_label.csv`).
- 311 of the 991 have IAT = 0. The cause of the other 680 is unexplained. (Our earlier division-by-zero guess only covers the 311.)
- Negative values: only `IAT` has any, and only 2 rows (one DDOS-UDP_FLOOD, one DOS-UDP_FLOOD, both Number = 100; min -0.0178). Cause unknown.
- Ranges (`descriptive_statistics.csv`): flag and protocol columns stay within 0 to 1; `_count` columns and Number stay at or below 100; Time_To_Live stays at or below 255.
- Not yet checked: row-level logic such as Min <= AVG <= Max.

## 5. Duplicate records
- 24,013,505 rows (53.34%) are exact duplicates: same 39 feature values and same label as an earlier row. 20,382,958 distinct feature vectors exist.
- Duplicates concentrate in flood classes: DDOS-ICMP_FLOOD 72.3%, DDOS-RSTFINFLOOD 67.6%, DDOS-SYNONYMOUSIP_FLOOD 66.0%, DDOS-TCP_FLOOD 63.8%, DDOS-UDP_FLOOD 62.1%, DDOS-PSHACK_FLOOD 58.1%, DOS-TCP_FLOOD 56.2%. Most rare classes have under 3%; several have 0% (`duplicates_by_label.csv`).
- What it means: with this many duplicates, a random train/test split puts identical rows on both sides, so test scores would overstate real performance. This is the main leakage risk for Stage 6.
- Method limit: rows are compared by a 64-bit hash, so a false match between different rows is possible but extremely unlikely at this size.

## 6. Identical features with different labels (conflicts)
- 529,857 feature vectors appear under 2 or more labels, covering 13,776,438 rows (30.60%). One vector is shared by 8 labels.
- 142 distinct label combinations exist, but six account for 99.75% of conflicting rows (`label_conflict_combinations.csv`):
  - DDOS-SYN_FLOOD + DDOS-SYNONYMOUSIP_FLOOD + DOS-SYN_FLOOD: about 4.84 million rows
  - DDOS-TCP_FLOOD + DOS-TCP_FLOOD: about 4.31 million rows
  - DDOS-UDP_FLOOD + DOS-UDP_FLOOD: about 3.87 million rows
  - plus three smaller pairs among the SYN-type labels
- Inference: the DoS and DDoS versions of the same flood type look identical in a packet window, because the window does not record how many sources sent the packets.
- A second, much smaller cluster involves BENIGN with MITM-ARPSPOOFING, DNS_SPOOFING, RECON-HOSTDISCOVERY, VULNERABILITYSCAN, BROWSERHIJACKING and others (a few thousand rows), and RECON-OSSCAN + RECON-PORTSCAN (4,674 rows).
- What it means: in the 34-class setup these conflicts put a hard ceiling on achievable accuracy. In an 8-class setup (benign + 7 categories) the DoS-vs-DDoS conflicts remain, because they are different categories. Only in a binary setup do the flood conflicts disappear.

## 7. Redundant features (all checked row by row over all rows)
- IPv = LLC in every row.
- IPv = LLC = 1 - ARP in every row (largest difference 2.22e-16, rounding error).
- AVG = Tot size in every row.
- Variance = Std squared in all 45,018,564 rows where both exist.
- Result: 4 of the 39 features (LLC, IPv, Tot size, Variance) are fully determined by other columns, leaving 35 distinct pieces of information. No column has been dropped; the decision is for Stage 4.

## 8. Window size and the Number column
- Every label sits almost entirely in one window size (`number_by_label.csv`):
  - 19 labels (all DDoS, all DoS, all Mirai): 99.1% to 99.9% of rows have Number = 100.
  - 15 labels (BENIGN, Recon, web attacks, brute force, spoofing): 99.9% to 100% have Number = 10.
- This matches the paper, which grouped packets into windows of 10 or 100 depending on the attack.
- What it means: Number alone almost identifies which half of the label list a row belongs to. It describes how the dataset was built, not how traffic behaves, so a model could use it as a shortcut.
- Untested hypothesis: columns that scale with window size (Tot sum, ack/syn/fin/rst counts) may carry a similar signal, so dropping Number alone may not remove the shortcut.

## 9. Descriptive statistics
- Full table: `descriptive_statistics.csv` (count, mean, std, min, max per feature; infinite cells excluded and counted).
- Time_To_Live matches the paper's `Duration` closely (mean 66.5 vs 66.4, max 255 for both). This supports the inference that it is the same column renamed.
- Several columns do NOT match the paper's Table 5: Header_Length (our mean 13.7, max 60; paper mean 76,706), Rate (our finite max 1.57e7; paper 8.39e6), Tot sum (our mean 10,953; paper 1,308), IAT (our mean 0.01; paper 83 million), and the count columns. Table 5 is therefore not a reliable reference for these files.
- IAT: range -0.0178 to 78,612, units unknown.

## 10. Truncated files and missing rows
- Nine files end mid-row. They were downloaded twice and are byte-identical (same SHA-256), so the server provides them this way.
- Compared with Table 3 of the paper, 33 of 34 labels have 95.5% to 96.3% of the paper's rows (`counts_vs_paper.csv`). Class proportions are therefore preserved, consistent with a random slice of shuffled data being absent. This is an inference.
- VulnerabilityScan is the exception: 357,583 rows vs the paper's 37,382 (about 9.6 times). The paper's own Recon total (354,565) is built from the 37,382 figure, so this is either an error repeated in the paper or extra VulnerabilityScan rows in the released files. Cause not established.
- If VulnerabilityScan had the same ratio as the other labels, roughly 2 million rows (about 4.3%) would be missing compared with the paper. The cause is not established.

## 11. Open questions and decisions for later stages
1. Duplicates: keep, or remove before splitting? (Stage 4/6; affects class balance and leakage.)
2. Conflicting rows: keep, or merge labels? Depends on the classification objective.
3. Classification objective: 34 classes, 8 classes (benign + 7 categories) or binary. To be agreed with Student 2.
4. The nine truncated last rows, the 991 infinite Rate values, the 670 missing Std/Variance rows, and the 2 negative IAT rows: handling rule for each, documented in Stage 4.
5. Redundant columns (LLC, IPv, Tot size, Variance): drop or keep.
6. Number (and possibly other window-size-dependent columns): keep, drop, or report both ways.
7. Source of the missing ~2 million rows: unexplained; the dataset authors could be asked.

## 12. Scripts and outputs
| Script | Output |
|---|---|
| `01_build_manifest.py` | `file_manifest.csv` |
| `02_check_schema.py` | `label_counts.csv` |
| `03_check_columns.py` | `column_quality_by_file.csv` |
| `04_inspect_problem_rows.py` | `problem_rows_by_label.csv` |
| `05_compare_with_paper.py` | `counts_vs_paper.csv` |
| `06_verify_hypotheses.py` | (printed output) |
| `07_inspect_negative_values.py` | `negative_iat_by_label.csv` |
| `08_verify_dtypes.py` | `column_types_verified.csv` |
| `09_duplicates_and_conflicts.py` | `duplicates_by_label.csv` |
| `10_label_conflict_combinations.py` | `label_conflict_combinations.csv` |
| `11_number_by_label.py` | `number_by_label.csv` |
| `12_descriptive_statistics.py` | `descriptive_statistics.csv` |
| `13_check_arp_relationship.py` | (printed output) |