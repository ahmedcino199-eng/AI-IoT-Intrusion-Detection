# Model training and evaluation report

AI-based IoT intrusion detection on CICIoT2023.

## 1. Objective
Classify a window of network traffic into one of 34 labels (33 attacks and benign). The 8 families are derived from the predicted label.

## 2. Data
The prepared data of the pipeline (`README_data_pipeline.md`): 16,560,841 training rows and 4,140,209 test rows. Row counts per label matched `split_summary.csv`. Inputs are 40 columns with `Number` and 39 without.

## 3. Method
- **Validation:** 5% of training rows (828,043), stratified by label, seed 42.
- **Training sample:** at most 100,000 rows per label (2,344,884 rows) to compare models; 300,000 per label (5,861,033 rows) for the final model. Scores are measured on the natural class distribution.
- **Models:** majority class, linear classifier, decision tree, random forest, XGBoost with and without square-root inverse-frequency class weights.
- **Selection:** validation macro-F1 over 34 labels. The test set was evaluated after the choice was frozen.
- **Tuning:** more boosting rounds, depth 10, and more data, on the `with_number` set. The best setup (300,000 rows per label, depth 8, learning rate 0.15, subsample 0.8, column sample 0.8, early stopping) was then repeated without `Number`.

## 4. Validation results (34 labels, macro-F1)
| Model | With Number | Without Number |
|---|---|---|
| Majority class | 0.003 | 0.003 |
| Linear | 0.498 | 0.493 |
| Decision tree | 0.592 | 0.588 |
| Random forest | 0.613 | 0.613 |
| XGBoost, weighted | 0.629 | 0.630 |
| XGBoost, unweighted | 0.645 | 0.642 |
| XGBoost, tuned (final) | 0.653 | 0.651 |

Unweighted XGBoost beat the weighted one on macro-F1; the weighted one had slightly higher macro recall. The deeper trees tried did not help. All tables: `ml_results/validation_summary.csv`.

## 5. Test results
| Features | Labels | Accuracy | Macro precision | Macro recall | Macro-F1 | Weighted F1 |
|---|---|---|---|---|---|---|
| With Number | 34 | 0.791 | 0.733 | 0.638 | 0.649 | 0.786 |
| Without Number | 34 | 0.791 | 0.728 | 0.636 | 0.647 | 0.786 |
| With Number | 8 | 0.849 | 0.828 | 0.705 | 0.736 | 0.848 |
| Without Number | 8 | 0.849 | 0.827 | 0.704 | 0.734 | 0.848 |

Test scores are close to validation scores.

![8 families, without Number](ml_results/without_number_confusion_8.png)

![34 labels, without Number](ml_results/without_number_confusion_34.png)

### Per label (without Number)
| Label | Precision | Recall | F1 | Test rows |
|---|---|---|---|---|
| DDOS-RSTFINFLOOD | 1.000 | 0.997 | 0.998 | 249,726 |
| DDOS-PSHACK_FLOOD | 0.999 | 0.998 | 0.998 | 327,463 |
| MIRAI-GREIP_FLOOD | 0.998 | 0.998 | 0.998 | 138,717 |
| DDOS-ICMP_FLOOD | 1.000 | 0.997 | 0.998 | 378,706 |
| MIRAI-UDPPLAIN | 0.998 | 0.998 | 0.998 | 152,980 |
| MIRAI-GREETH_FLOOD | 0.998 | 0.996 | 0.997 | 179,167 |
| DDOS-UDP_FRAGMENTATION | 0.978 | 0.992 | 0.985 | 54,677 |
| DDOS-ACK_FRAGMENTATION | 0.977 | 0.992 | 0.984 | 54,302 |
| DDOS-ICMP_FRAGMENTATION | 0.974 | 0.993 | 0.984 | 86,228 |
| DOS-HTTP_FLOOD | 0.889 | 0.955 | 0.921 | 13,688 |
| DDOS-SLOWLORIS | 0.804 | 0.944 | 0.869 | 4,480 |
| BENIGN | 0.872 | 0.832 | 0.851 | 209,447 |
| DDOS-HTTP_FLOOD | 0.886 | 0.794 | 0.838 | 5,519 |
| MITM-ARPSPOOFING | 0.788 | 0.787 | 0.788 | 53,789 |
| DDOS-UDP_FLOOD | 0.724 | 0.833 | 0.775 | 375,388 |
| DNS_SPOOFING | 0.761 | 0.686 | 0.722 | 33,384 |
| DOS-UDP_FLOOD | 0.783 | 0.653 | 0.712 | 344,170 |
| RECON-HOSTDISCOVERY | 0.679 | 0.714 | 0.696 | 25,572 |
| DDOS-TCP_FLOOD | 0.744 | 0.623 | 0.678 | 307,748 |
| VULNERABILITYSCAN | 0.544 | 0.822 | 0.655 | 71,256 |
| DOS-TCP_FLOOD | 0.576 | 0.703 | 0.633 | 222,441 |
| DDOS-SYNONYMOUSIP_FLOOD | 0.438 | 0.844 | 0.577 | 233,266 |
| DOS-SYN_FLOOD | 0.594 | 0.524 | 0.557 | 226,742 |
| BROWSERHIJACKING | 0.767 | 0.335 | 0.467 | 1,112 |
| DICTIONARYBRUTEFORCE | 0.769 | 0.331 | 0.463 | 2,504 |
| DDOS-SYN_FLOOD | 0.689 | 0.314 | 0.431 | 349,854 |
| COMMANDINJECTION | 0.614 | 0.282 | 0.386 | 1,030 |
| RECON-PORTSCAN | 0.510 | 0.285 | 0.366 | 15,358 |
| RECON-OSSCAN | 0.453 | 0.143 | 0.217 | 18,464 |
| BACKDOOR_MALWARE | 0.438 | 0.086 | 0.144 | 615 |
| SQLINJECTION | 0.846 | 0.066 | 0.122 | 1,004 |
| XSS | 0.276 | 0.057 | 0.094 | 741 |
| RECON-PINGSWEEP | 0.283 | 0.039 | 0.069 | 432 |
| UPLOADING_ATTACK | 0.086 | 0.013 | 0.022 | 239 |

## 6. Analysis
- **Detection is much better than naming:** 0.65% of attack rows are predicted benign.
- **False alarms:** 16.8% of benign rows are predicted as an attack, which is high for operational use.
- **DoS against DDoS:** for example, 34% of DoS UDP flood rows are predicted as DDoS UDP flood.
- **SYN floods:** 50% of DDoS SYN flood rows are predicted as synonymous-IP flood.
- **Rare attacks** (web, upload, backdoor) have very low recall and are often predicted as vulnerability scan.

## 7. Limitations
- **Window size:** `Number` reflects how the dataset was built. A small tree still guesses whether the window is large with 99.9% accuracy without `Number`, and 99.4% without `Tot sum` and the counts. Removing columns does not remove this shortcut, and traffic type and window size are tangled.
- **Conflicting labels:** about 5% of test rows have the same inputs as a training row under another label.
- **Evaluation scope:** random row split of one laboratory dataset. Nothing shows performance on live traffic or unseen attacks.
- **Training sample:** the largest labels were capped, so not all training rows were used.
- **Confidence** values are model probabilities and were not calibrated.

## 8. Verification
13 automated tests passed in Colab (Python 3.13): split, label mapping, feature order, single and batch prediction, reloading and invalid input.

## 9. Possible improvements
A two-stage model (family, then label), thresholds to reduce false alarms (chosen on validation), probability calibration, and a capture-based or time-based evaluation if the source information becomes available.
