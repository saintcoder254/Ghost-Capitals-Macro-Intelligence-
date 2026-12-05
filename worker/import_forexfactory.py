"""Manual importer for a user-downloaded Forex Factory calendar CSV.
Does not scrape or automate access to Forex Factory.
"""
import argparse, csv, json
from datetime import datetime
from pathlib import Path

SERIES_MAP = {
    "cpi": "CPIAUCSL", "core cpi": "CPILFESL",
    "non-farm employment change": "PAYEMS", "nonfarm payrolls": "PAYEMS",
    "unemployment rate": "UNRATE", "core pce price index": "PCEPILFE",
    "pce price index": "PCEPI",
}
def number(value):
    value=(value or "").strip().replace(",","").replace("%","")
    if not value or value in {"-","N/A","NA"}: return None
    mult=1000 if value.endswith("K") else 1000000 if value.endswith("M") else 1
    if mult != 1: value=value[:-1]
    try: return float(value)*mult
    except ValueError: return None

def main():
    p=argparse.ArgumentParser()
    p.add_argument("csv_file",type=Path)
    p.add_argument("--captured-at",required=True,help="Timezone-aware ISO timestamp, e.g. 2026-12-05T10:00:00Z")
    p.add_argument("--source-url",default="https://www.forexfactory.com/calendar")
    p.add_argument("--events-out",type=Path,default=Path("data/manual_calendar_events.json"))
    p.add_argument("--consensus-out",type=Path,default=Path("data/consensus_archive.json"))
    a=p.parse_args()
    captured=datetime.fromisoformat(a.captured_at.replace("Z","+00:00"))
    if captured.tzinfo is None: raise SystemExit("captured-at must include timezone")
    events=[]
    archive=json.loads(a.consensus_out.read_text()) if a.consensus_out.exists() else []
    with a.csv_file.open(newline="",encoding="utf-8-sig") as fh:
        for raw in csv.DictReader(fh):
            row={(k or "").strip().lower().replace(" ","_"):(v or "").strip() for k,v in raw.items()}
            name=row.get("event",row.get("title",""))
            date=row.get("date","")
            if not name or not date: continue
            forecast=number(row.get("forecast",row.get("consensus","")))
            actual=number(row.get("actual",""))
            previous=number(row.get("previous",""))
            currency=row.get("currency","")
            impact=row.get("impact","")
            events.append({
                "id":"ff-manual-"+date+"-"+name.lower().replace(" ","-"),
                "name":name,"date":date,"currency":currency,"importance":impact.upper(),
                "forecast":forecast,"previous":previous,"actual":actual,
                "status":"MANUALLY_IMPORTED","source":"Forex Factory (manual user export)",
                "source_url":a.source_url,"captured_at":captured.isoformat(),
                "verification":"User-downloaded CSV; verify event date/time and figures."
            })
            series=next((v for k,v in SERIES_MAP.items() if k in name.lower()),None)
            period=row.get("observation_date","")
            release=row.get("release_date_iso",date)
            if series and forecast is not None and period:
                archive.append({
                    "series_id":series,"observation_date":period,"release_date":release,
                    "consensus_value":forecast,"unit":row.get("unit","VERIFY_UNIT"),
                    "captured_at":captured.isoformat(),"source":"Forex Factory (manual user export)",
                    "source_url":a.source_url,"actual_value":actual,
                    "actual_source_url":a.source_url if actual is not None else None
                })
    a.events_out.parent.mkdir(parents=True,exist_ok=True)
    a.events_out.write_text(json.dumps(events,indent=2),encoding="utf-8")
    a.consensus_out.parent.mkdir(parents=True,exist_ok=True)
    a.consensus_out.write_text(json.dumps(archive,indent=2),encoding="utf-8")
    print(json.dumps({"events_imported":len(events),"archive_total":len(archive)},indent=2))
if __name__=="__main__": main()
