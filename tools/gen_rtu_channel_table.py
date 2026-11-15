"""Build data/rtu_channel_rows.csv: channel and protocol of each UTR in the app's RTU table.

Source: the NMR5 SCADA database extract in docs/nmr5_db4_2026-07-14 (RANGER_SORTU joined with RANGER_SOPCP by
CHANUM). Values are copied as they are in the database; only SPROTO 101/104 get the full protocol name.
Usage (from the repo root): uv run --no-project python tools/gen_rtu_channel_table.py
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "docs" / "nmr5_db4_2026-07-14"
PROTOCOLS = {"101": "IEC 60870-5-101", "104": "IEC 60870-5-104"}
COLUMNS = ["utr", "logic", "canal", "canal_alternativo", "endereco", "protocolo", "tipo_canal", "baud", "ip", "porta"]


def read(name: str) -> list[dict[str, str]]:
    with open(DB / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    rtus = {row["RTUNAM"]: row for row in read("RANGER_SORTU.csv")}
    channels = {row["CHANUM"]: row for row in read("RANGER_SOPCP.csv")}
    with open(ROOT / sys.argv[1] if len(sys.argv) > 1 else ROOT / "data" / "rtu_rows.csv", encoding="utf-8") as h:
        app_utrs = [row["utr"] for row in csv.DictReader(h)]
    missing = [utr for utr in app_utrs if utr not in rtus]
    if missing:
        print(f"UTRs of the app table not found in RANGER_SORTU: {missing}", file=sys.stderr)
        return 1
    out_rows = []
    for utr in app_utrs:
        rtu = rtus[utr]
        channel = channels.get(rtu["CHANUM"], {})
        tcp = channel.get("CHWTYP") == "TCP"
        out_rows.append({
            "utr": utr,
            "logic": rtu["RTUNUM"],
            "canal": rtu["CHANUM"],
            "canal_alternativo": channel.get("ALTCHN", ""),
            "endereco": rtu["PHYADD"],
            "protocolo": PROTOCOLS.get(rtu["SPROTO"], rtu["SPROTO"]),
            # CHWTYP as stored: PCI = serial board channel, TCP = network channel.
            "tipo_canal": channel.get("CHWTYP", ""),
            # BAUD is only meaningful on serial channels; IP/port (UDPIPA/UDPRSK) only on TCP channels.
            "baud": "" if tcp else channel.get("BAUD", ""),
            "ip": channel.get("UDPIPA", "") if tcp else "",
            "porta": channel.get("UDPRSK", "") if tcp else "",
        })
    out = ROOT / "data" / "rtu_channel_rows.csv"
    with open(out, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(out_rows)
    print(f"{out}: {len(out_rows)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
