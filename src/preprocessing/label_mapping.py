"""Mapping from the 34 CICIoT2023 labels to 8 families (BENIGN + 7 attack categories).

Grouping follows Table 3 of Neto et al., Sensors 2023, 23(13), 5941. Importable:

    from label_mapping import LABEL_TO_FAMILY
    df["Family"] = df["Label"].map(LABEL_TO_FAMILY)

Run as a script from the project root to check coverage and list the families:
    python src/preprocessing/label_mapping.py
"""
from pathlib import Path

import pandas as pd

LABEL_TO_FAMILY = {
    "BENIGN": "Benign",
    # DDoS (12)
    "DDOS-ACK_FRAGMENTATION": "DDoS",
    "DDOS-HTTP_FLOOD": "DDoS",
    "DDOS-ICMP_FLOOD": "DDoS",
    "DDOS-ICMP_FRAGMENTATION": "DDoS",
    "DDOS-PSHACK_FLOOD": "DDoS",
    "DDOS-RSTFINFLOOD": "DDoS",
    "DDOS-SLOWLORIS": "DDoS",
    "DDOS-SYN_FLOOD": "DDoS",
    "DDOS-SYNONYMOUSIP_FLOOD": "DDoS",
    "DDOS-TCP_FLOOD": "DDoS",
    "DDOS-UDP_FLOOD": "DDoS",
    "DDOS-UDP_FRAGMENTATION": "DDoS",
    # DoS (4)
    "DOS-HTTP_FLOOD": "DoS",
    "DOS-SYN_FLOOD": "DoS",
    "DOS-TCP_FLOOD": "DoS",
    "DOS-UDP_FLOOD": "DoS",
    # Mirai (3)
    "MIRAI-GREETH_FLOOD": "Mirai",
    "MIRAI-GREIP_FLOOD": "Mirai",
    "MIRAI-UDPPLAIN": "Mirai",
    # Recon (5)
    "RECON-HOSTDISCOVERY": "Recon",
    "RECON-OSSCAN": "Recon",
    "RECON-PINGSWEEP": "Recon",
    "RECON-PORTSCAN": "Recon",
    "VULNERABILITYSCAN": "Recon",
    # Web-based (6)
    "BACKDOOR_MALWARE": "Web",
    "BROWSERHIJACKING": "Web",
    "COMMANDINJECTION": "Web",
    "SQLINJECTION": "Web",
    "UPLOADING_ATTACK": "Web",
    "XSS": "Web",
    # Brute force (1)
    "DICTIONARYBRUTEFORCE": "BruteForce",
    # Spoofing (2)
    "DNS_SPOOFING": "Spoofing",
    "MITM-ARPSPOOFING": "Spoofing",
}

FAMILIES = ["Benign", "DDoS", "DoS", "Mirai", "Recon", "Web", "BruteForce", "Spoofing"]


if __name__ == "__main__":
    counts = pd.read_csv("reports/cleaning_counts_by_label.csv").set_index("Label")
    missing = sorted(set(counts.index) - set(LABEL_TO_FAMILY))
    extra = sorted(set(LABEL_TO_FAMILY) - set(counts.index))
    print(f"Labels in the data: {len(counts)}   labels in the mapping: {len(LABEL_TO_FAMILY)}")
    print(f"In the data but not in the mapping: {missing or 'none'}")
    print(f"In the mapping but not in the data: {extra or 'none'}")
    assert not missing and not extra, "mapping does not match the data"
    assert set(LABEL_TO_FAMILY.values()) == set(FAMILIES)

    family = counts.index.map(LABEL_TO_FAMILY)
    table = pd.DataFrame({
        "labels": counts["final_rows"].groupby(family).size(),
        "raw_rows": counts["raw_rows"].groupby(family).sum(),
        "final_rows": counts["final_rows"].groupby(family).sum(),
    }).reindex(FAMILIES)
    table["pct_of_final_rows"] = (100 * table["final_rows"] / table["final_rows"].sum()).round(2)
    print("\nFamilies (raw = before cleaning, final = after cleaning):")
    print(table.to_string())

    out = counts[["final_rows"]].copy()
    out.insert(0, "Family", family)
    out.sort_values(["Family", "final_rows"], ascending=[True, False]).rename_axis("Label").to_csv(
        "reports/label_mapping.csv", lineterminator="\n")
    print("\nSaved to reports/label_mapping.csv")