# Feature Dictionary: CICIoT2023 MERGED_CSV

Columns in file order (40 = 39 features + Label). All 63 files share this header.

**How to read this table**
- **dtype:** verified on all 45,019,234 labelled rows (`reports/column_types_verified.csv`). Every feature column is numeric in every file. The nine `int64` columns hold only whole numbers; all `float64` columns contain decimals.
- **Source:** `paper` = from the authors' feature table (Neto et al., Sensors 2023, Table 4); `inference` = our reading of the data; `verified` = tested row by row on all data; `undocumented` = not in the paper's table.
- **Proposed role:** a PROPOSAL, not yet agreed with Student 2. Nothing has been dropped from any data file.
- Every row summarizes a window of packets (10 or 100 packets depending on the attack group), with values averaged, so flag and protocol columns hold fractions between 0 and 1, not strict 0/1 values.
- Ranges and means are in `reports/descriptive_statistics.csv`. The paper's Table 5 does NOT reliably match these files (see `eda_report.md`, section 9), so it is not used as a reference.

| # | Column | dtype | Meaning | Source | Proposed role / notes |
|---|---|---|---|---|---|
| 1 | Header_Length | float64 | Header length of the packets in the window | paper | Include. Our range is 0 to 60 (mean 13.7); the paper's table implies a far larger scale |
| 2 | Protocol Type | int64 | Numeric protocol code. Values seen in the first file (0, 1, 6, 17, 47) match IP protocol numbers (6 = TCP, 17 = UDP, 1 = ICMP, 47 = GRE) | paper + inference | Include; numeric code used as a category, decide encoding in Stage 5. Whole numbers in every row, although the paper's statistics table implies averaged (non-integer) values |
| 3 | Time_To_Live | float64 | Packet time-to-live | inference (the paper's `Duration` is described as TTL; mean 66.5 vs 66.4 and max 255 for both) | Include |
| 4 | Rate | float64 | Packet transmission rate | paper | Include; 991 +inf values (none negative) to handle in Stage 4. Finite max is 1.57e7 |
| 5 | fin_flag_number | float64 | FIN flag value (window average) | paper | Include |
| 6 | syn_flag_number | float64 | SYN flag value (window average) | paper | Include |
| 7 | rst_flag_number | float64 | RST flag value (window average) | paper | Include |
| 8 | psh_flag_number | float64 | PSH flag value (window average) | paper | Include |
| 9 | ack_flag_number | float64 | ACK flag value (window average) | paper | Include |
| 10 | ece_flag_number | float64 | ECE flag value (window average) | paper | Include; almost always 0 (mean 0.00003), do not drop for that reason alone |
| 11 | cwr_flag_number | float64 | CWR flag value (window average) | paper | Include; almost always 0 (mean 0.00001) |
| 12 | ack_count | int64 | Packets with ACK flag set in the same flow | paper | Include. Counts packets in the window (max 100), so it may scale with window size; untested whether it leaks window size |
| 13 | syn_count | int64 | Packets with SYN flag set in the same flow | paper | Include; same note as ack_count |
| 14 | fin_count | int64 | Packets with FIN flag set in the same flow | paper | Include; same note as ack_count |
| 15 | rst_count | int64 | Packets with RST flag set in the same flow | paper | Include; same note as ack_count |
| 16 | HTTP | float64 | Application protocol is HTTP | paper | Include |
| 17 | HTTPS | float64 | Application protocol is HTTPS | paper | Include |
| 18 | DNS | float64 | Application protocol is DNS | paper | Include |
| 19 | Telnet | float64 | Application protocol is Telnet | paper | Include; rare |
| 20 | SMTP | float64 | Application protocol is SMTP | paper | Include; rare |
| 21 | SSH | float64 | Application protocol is SSH | paper | Include |
| 22 | IRC | float64 | Application protocol is IRC | paper | Include; rare |
| 23 | TCP | float64 | Transport protocol is TCP | paper | Include |
| 24 | UDP | float64 | Transport protocol is UDP | paper | Include |
| 25 | DHCP | float64 | Application protocol is DHCP | paper | Include; rare |
| 26 | ARP | float64 | Link-layer protocol is ARP | paper | Include (the one to keep from the group ARP / IPv / LLC). IPv = LLC = 1 - ARP in all 45,019,234 rows (verified, largest difference 2.2e-16) |
| 27 | ICMP | float64 | Network-layer protocol is ICMP | paper | Include |
| 28 | IGMP | float64 | Protocol is IGMP | undocumented (not in the paper's feature table) | Include; rare |
| 29 | IPv | float64 | Network-layer protocol is IP | paper + verified | Equals 1 - ARP in every row and equals LLC in every row. Proposed: exclude as redundant (decide in Stage 4) |
| 30 | LLC | float64 | Link-layer protocol is LLC | paper + verified | Equals 1 - ARP in every row and equals IPv in every row. Proposed: exclude as redundant (decide in Stage 4) |
| 31 | Tot sum | int64 | Sum of packet lengths in the window | paper | Include. A sum over the window, so it may scale with window size; untested |
| 32 | Min | int64 | Minimum packet length | paper | Include |
| 33 | Max | int64 | Maximum packet length | paper | Include |
| 34 | AVG | float64 | Average packet length | paper + verified | Identical to Tot size in all rows. Proposed: keep this one of the pair |
| 35 | Std | float64 | Standard deviation of packet length | paper | Include; 670 missing (all rows with Number = 1) |
| 36 | Tot size | float64 | Described by the paper as "packet's length" | paper + verified | Identical to AVG in all rows. Proposed: exclude as duplicate (decide in Stage 4) |
| 37 | IAT | float64 | Time difference between packets, averaged over the window | paper | Include. Full-data range is -0.0178 to 78,612 (mean about 0.01), which does NOT match the paper's table (mean about 83 million), so units are unknown. Only 2 rows are negative (both UDP floods, Number = 100). Exactly 0 in 311 rows, all of which have infinite Rate |
| 38 | Number | int64 | Number of packets in the window | paper | REVIEW (tested). 19 labels (all DDoS, DoS and Mirai) have 99.1% to 99.9% of rows at Number = 100; the other 15 labels have 99.9% to 100% at Number = 10. It almost identifies which half of the label list a row belongs to, and reflects how the dataset was built, not how traffic behaves. Decision (keep / drop / report both ways) for Stage 4/5 |
| 39 | Variance | float64 | Variance of packet lengths | paper + verified | Equals Std squared in all 45,018,564 rows where both are present (tolerance 1e-6), so it is redundant with Std (a nonlinear relationship). Proposed: keep ONE of Std/Variance; decide in Stage 4 |
| 40 | Label | object | Traffic category (34 values: BENIGN + 33 attacks) | paper | TARGET. Never an input feature |

## Summary of proposed exclusions (none applied yet)
- **Label:** target, not an input.
- **IPv and LLC:** both equal 1 - ARP in every row (keep ARP).
- **Tot size:** exact duplicate of AVG in every row (keep AVG).
- **Variance:** equals Std squared in every row (keep Std).
- After these four, 35 distinct pieces of information remain out of 39 features.
- **Under review, not excluded:** Number (tested, near-perfect indicator of window size); possibly Tot sum and the four `_count` columns (untested); IAT (unclear units, 2 negative rows).
- The nearly constant columns (ece/cwr flags, Telnet, SMTP, IRC, IGMP, DHCP) stay. They are rare, but they might be what identifies a rare attack class.