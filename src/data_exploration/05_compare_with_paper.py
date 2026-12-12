"""Compare our per-label row counts with Table 3 of the CICIoT2023 paper.

Paper: Neto et al., Sensors 2023, 23(13), 5941.
Run from the project root:  python src/data_exploration/05_compare_with_paper.py
"""
import pandas as pd

PAPER_COUNTS = {
    "DDOS-ICMP_FLOOD": 7200504, "DDOS-UDP_FLOOD": 5412287, "DDOS-TCP_FLOOD": 4497667,
    "DDOS-PSHACK_FLOOD": 4094755, "DDOS-SYN_FLOOD": 4059190, "DDOS-RSTFINFLOOD": 4045285,
    "DDOS-SYNONYMOUSIP_FLOOD": 3598138, "DOS-UDP_FLOOD": 3318595, "RECON-PINGSWEEP": 2262,
    "DDOS-UDP_FRAGMENTATION": 286925, "DDOS-ACK_FRAGMENTATION": 285104,
    "DNS_SPOOFING": 178911, "RECON-HOSTDISCOVERY": 134378, "RECON-OSSCAN": 98259,
    "RECON-PORTSCAN": 82284, "DOS-HTTP_FLOOD": 71864, "VULNERABILITYSCAN": 37382,
    "DOS-TCP_FLOOD": 2671445, "DOS-SYN_FLOOD": 2028834, "BENIGN": 1098195,
    "MIRAI-GREETH_FLOOD": 991866, "MIRAI-UDPPLAIN": 890576, "MIRAI-GREIP_FLOOD": 751682,
    "DDOS-ICMP_FRAGMENTATION": 452489, "MITM-ARPSPOOFING": 307593, "UPLOADING_ATTACK": 1252,
    "DDOS-HTTP_FLOOD": 28790, "DDOS-SLOWLORIS": 23426, "DICTIONARYBRUTEFORCE": 13064,
    "BROWSERHIJACKING": 5859, "COMMANDINJECTION": 5409, "SQLINJECTION": 5245,
    "XSS": 3846, "BACKDOOR_MALWARE": 3218,
}

ours = pd.read_csv("reports/label_counts.csv").set_index("Label")["rows"]
paper = pd.Series(PAPER_COUNTS, name="paper_rows")

table = pd.DataFrame({"our_rows": ours, "paper_rows": paper})
table["our_fraction_of_paper"] = (table["our_rows"] / table["paper_rows"]).round(4)
table["rows_missing_vs_paper"] = table["paper_rows"] - table["our_rows"]
table = table.sort_values("our_fraction_of_paper")

print(table.to_string())
print(f"\nLabels in our data but not in the paper's table: {sorted(set(ours.index) - set(paper.index))}")
print(f"Labels in the paper's table but not in our data: {sorted(set(paper.index) - set(ours.index))}")
print(f"\nSum of our rows:   {int(table['our_rows'].sum()):,}")
print(f"Sum of paper rows: {int(table['paper_rows'].sum()):,}")

table.rename_axis("Label").to_csv("reports/counts_vs_paper.csv", lineterminator="\n")
print("\nSaved to reports/counts_vs_paper.csv")