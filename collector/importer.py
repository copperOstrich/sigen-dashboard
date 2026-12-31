"""Import past daily energy from a mySigen export, so history starts when the system did.

In the mySigen app: Statistics (or the station's data page) -> Energy -> choose Day view ->
export. The file is "stationData-...-Energy.xlsx" with one row per day:

  Date | Solar Production Energy (kWh) | Load Consumed Energy (kWh) | Battery Charge Energy (kWh) |
  Battery Discharge Energy (kWh) | To EVAC (kWh) | Grid Imported Energy (kWh) |
  Grid Exported Energy (kWh) | Revenue(A$)

Put it (or a CSV with the same columns) in the data folder's "import" folder and restart the
collector.

Retailer bills for days older than the retailer's own service reaches (Amber: about 90 days)
can go in the same folder as a CSV, one row per bill, amounts in dollars incl. GST:

  start,end,energy_cost,export_credit,avg_buy_c
  2026-05-10,2026-05-31,18.94,30.48,19.35

energy_cost is the usage and network demand charges (not the supply charge or membership fee,
which come from RETAILER_SUPPLY_C_DAY / RETAILER_FEE_MONTHLY); export_credit is what the bill
credits for exports; avg_buy_c (optional) is the bill's average usage rate in c/kWh. Each bill is
spread over its days that have no costs yet, in proportion to each day's grid use and exports
from the imported mySigen days, after taking off days whose costs are already known. Each file is imported once and renamed to "*.imported". Bills are also kept, and
from 1.14 a bill wins over everything else for its period: each day's bought and earned amounts are
scaled so the period adds up to the bill exactly (see Store.daily). Imported days only fill in
days the collector didn't record itself; they never replace its own readings.

Amber's usage report (Amber app: Usage, download, or the monthly email, "Amber Usage <start> to
<end>.csv": one row per 5-minute interval and channel with Price, Usage, Cost in cents and Read
Quality) can go in the same folder too: each day's import and export cost is taken from it exactly,
by Amber's own Day column, and kept in preference to Amber's API figures. Other exports
(the 5-minute "Power" file, or yearly totals) are recognised and skipped.

Standard library only: an .xlsx file is a zip of XML.
"""
import csv
import io
import threading
from datetime import datetime, timedelta, timezone
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
COLUMNS = {  # mySigen header -> our field
    "solar production energy": "pv", "load consumed energy": "load", "battery charge energy": "charge",
    "battery discharge energy": "discharge", "to evac": "ev", "grid imported energy": "import",
    "grid exported energy": "export",
}
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _col_index(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


# A spreadsheet is a zip: a small file can unpack to gigabytes (a "zip bomb"). A year of mySigen
# history unpacks to a few MB, so anything far bigger is refused before it's read.
XLSX_PART_MAX = 20 * 1024 * 1024
XLSX_MAX_COLS = 64        # exports have about 20 columns; a cell far to the right would make every row huge
XLSX_MAX_ROWS = 200_000


def _xlsx_part(z, name):
    info = z.getinfo(name)
    if info.file_size > XLSX_PART_MAX or (info.compress_size and info.file_size / info.compress_size > 400):
        raise ValueError(f"{name} unpacks to {info.file_size / 1e6:.0f} MB, too big to be an export")
    with z.open(name) as f:
        data = f.read(XLSX_PART_MAX + 1)   # don't trust the size in the header alone
    if len(data) > XLSX_PART_MAX:
        raise ValueError(f"{name} is too big to be an export")
    return data


def read_xlsx(path):
    """Rows of the first worksheet as lists of strings."""
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(_xlsx_part(z, "xl/sharedStrings.xml")).findall("m:si", NS):
                shared.append("".join(t.text or "" for t in si.iter(f"{{{NS['m']}}}t")))
        sheets = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
        root = ET.fromstring(_xlsx_part(z, sheets[0]))
    rows = []
    for r in root.iter(f"{{{NS['m']}}}row"):
        vals = {}
        for c in r.findall("m:c", NS):
            t, v = c.get("t"), c.find("m:v", NS)
            if t == "inlineStr":
                text = "".join(x.text or "" for x in c.iter(f"{{{NS['m']}}}t"))
            elif v is None:
                text = ""
            elif t == "s":
                text = shared[int(v.text)]
            else:
                text = v.text or ""
            col = _col_index(c.get("r"))
            if col >= XLSX_MAX_COLS:
                raise ValueError(f"a cell in column {col + 1}: too wide to be an export")
            vals[col] = text
        if vals:
            if len(rows) >= XLSX_MAX_ROWS:
                raise ValueError("too many rows to be an export")
            rows.append([vals.get(i, "") for i in range(max(vals) + 1)])
    return rows


def read_rows(path):
    path = Path(path)
    if path.suffix.lower() == ".xlsx":
        return read_xlsx(path)
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.reader(f))


def parse_daily(rows):
    """{day: {pv, load, ev, charge, discharge, import, export}} from a mySigen daily Energy export,
    or raises ValueError saying what the file is instead."""
    if not rows:
        raise ValueError("the file is empty")
    head = [re.sub(r"\s*\(.*?\)\s*", "", h or "").strip().lower() for h in rows[0]]
    fields = {i: COLUMNS[h] for i, h in enumerate(head) if h in COLUMNS}
    if not head or head[0] != "date" or len(fields) < 5:
        if any("power" in h for h in head):
            raise ValueError("this is the 5-minute Power export; the daily Energy export is the one to import")
        raise ValueError("it doesn't look like a mySigen Energy export (no Date and energy columns)")
    out = {}
    for r in rows[1:]:
        day = (r[0] or "").strip()[:10] if r else ""
        if not DAY.match(day):
            continue  # "total", or yearly / monthly rows
        rec = {}
        for i, f in fields.items():
            try:
                rec[f] = max(0.0, float(r[i]))
            except (ValueError, IndexError, TypeError):
                rec[f] = None  # "--"
        if any(v is not None for v in rec.values()):
            out[day] = rec
    if not out:
        raise ValueError("it has no daily rows (export the Day view, not Month, Year or Lifetime)")
    return out


def parse_bills(rows):
    """[{start, end, energy_cost, export_credit, avg_buy_c}] from a bills CSV, or None if it isn't one."""
    if not rows:
        return None
    head = [(h or "").strip().lower() for h in rows[0]]
    if not {"start", "end", "energy_cost", "export_credit"} <= set(head):
        return None
    ix = {h: i for i, h in enumerate(head)}
    out = []
    for r in rows[1:]:
        if not r or not DAY.match((r[ix["start"]] or "").strip()):
            continue
        num = lambda k: float(r[ix[k]]) if k in ix and ix[k] < len(r) and (r[ix[k]] or "").strip() else None
        b = {"start": r[ix["start"]].strip(), "end": r[ix["end"]].strip(), "energy_cost": num("energy_cost") or 0.0,
             "export_credit": num("export_credit") or 0.0, "avg_buy_c": num("avg_buy_c")}
        if not DAY.match(b["end"]) or b["end"] < b["start"]:
            raise ValueError(f"bill {b['start']}: end date isn't a date after the start")
        out.append(b)
    if not out:
        raise ValueError("the bills file has no rows")
    return out


def parse_amber_usage(rows):
    """{day: {import_kwh, import_cost, export_kwh, export_cost, estimated, avg_buy_c}} (costs in cents,
    export_cost negative when paid) from an Amber usage report, or None if it isn't one."""
    if not rows:
        return None
    head = [(h or "").strip().lower() for h in rows[0]]
    need = {"day", "channel type", "price", "usage", "cost", "read quality"}
    if not need <= set(head):
        return None
    ix = {h: i for i, h in enumerate(head)}
    out, prices, intervals = {}, {}, []
    aest = timezone(timedelta(hours=10))  # NEM time is always AEST (no daylight saving)
    for r in rows[1:]:
        if len(r) < len(head) or not DAY.match((r[ix["day"]] or "").strip()):
            continue
        day, ch = r[ix["day"]].strip(), r[ix["channel type"]].strip().lower()
        try:
            use, cost, price = float(r[ix["usage"]]), float(r[ix["cost"]]), float(r[ix["price"]])
        except ValueError:
            continue
        d = out.setdefault(day, {"import_kwh": 0.0, "import_cost": 0.0, "export_kwh": 0.0, "export_cost": 0.0,
                                 "estimated": False})
        if ch.startswith("feed"):
            d["export_kwh"] += abs(use); d["export_cost"] += cost
        else:
            d["import_kwh"] += use; d["import_cost"] += cost
            if ch == "general":
                prices.setdefault(day, []).append(price)
                # the interval's price, kept to price days the collector didn't record hour by hour
                # (NEM time is the interval's end; the local "Start Time" column can be an hour off in summer)
                if "nem time" in ix:
                    try:
                        end = datetime.strptime(r[ix["nem time"]].strip(), "%Y-%m-%d %H:%M:%S").replace(tzinfo=aest)
                        intervals.append((int(end.timestamp()) - 300, price))
                    except ValueError:
                        pass
        if r[ix["read quality"]].strip().upper() != "ACTUAL":
            d["estimated"] = True
    for day, ps in prices.items():
        out[day]["avg_buy_c"] = sum(ps) / len(ps)
    if not out:
        raise ValueError("the Amber usage report has no rows")
    out["_intervals"] = intervals  # [(start ts, buy c/kWh)], taken out by the caller
    return out


def reload_bills(store, data_dir, log=print):
    """Bills imported before 1.14 weren't kept: read them again from the *.imported files, once."""
    folder = Path(data_dir) / "import"
    if store.bills() or not folder.is_dir():
        return 0
    n = 0
    for f in sorted(folder.glob("*.csv.imported")):
        try:
            bs = parse_bills(read_rows(f))
        except (ValueError, OSError, IndexError):
            continue
        for b in bs or []:
            store.save_bill(b, source=f.name[:-len(".imported")])
            n += 1
    if n:
        log(f"Import: kept {n} bills from earlier imports; they now set those periods' costs exactly")
    return n


def import_folder(store, data_dir, log=print):
    """Import every new file in DATA_DIR/import (mySigen days first, then bills). Returns days imported."""
    folder = Path(data_dir) / "import"
    if not folder.is_dir():
        return 0
    total = 0
    # a file being read when the collector died (out of memory, say) is set aside, not retried for ever
    marker = folder / ".importing"
    try:
        stuck = folder / marker.read_text().strip()
        if stuck.name and stuck.is_file():
            log(f"Import: skipped {stuck.name}: reading it stopped the collector last time")
            stuck.rename(stuck.with_name(stuck.name + ".skipped"))
    except OSError:
        pass
    marker.unlink(missing_ok=True)
    files = [f for f in sorted(folder.iterdir()) if f.suffix.lower() in (".xlsx", ".csv") and not f.name.startswith(".")]
    bills = []
    for f in files:
        try:
            marker.write_text(f.name)
        except OSError:
            pass
        try:
            total += _import_one(store, f, bills, log)
        except Exception as e:  # noqa: BLE001 - one bad file must never stop the collector
            log(f"Import: skipped {f.name}: {e.__class__.__name__}: {e}")
            try:
                f.rename(f.with_name(f.name + ".skipped"))
            except OSError:
                pass
        finally:
            marker.unlink(missing_ok=True)
    for f, bs in bills:  # after the days, so each bill can be spread over them
        try:
            for b in bs:
                store.save_bill(b, source=f.name)
                r = store.apply_bill(b)
                log(f"Import: {f.name}: bill {b['start']} to {b['end']}: ${b['energy_cost']:.2f} energy, "
                    f"${b['export_credit']:.2f} credit, spread over {r['filled']} days"
                    + (f" ({r['known']} days already had costs)" if r["known"] else "")
                    + ("" if r["filled"] else "; no days without costs and with imported figures to spread it over"))
            f.rename(f.with_name(f.name + ".imported"))
        except Exception as e:  # noqa: BLE001
            log(f"Import: skipped {f.name}: {e.__class__.__name__}: {e}")
            try:
                f.rename(f.with_name(f.name + ".skipped"))
            except OSError:
                pass
    return total


def _import_one(store, f, bills, log):
    """Import one file; returns mySigen days imported. Bills are collected in `bills` for later."""
    if f.suffix.lower() == ".csv":
        try:
            rows = read_rows(f)
            b = parse_bills(rows)
            usage = None if b is not None else parse_amber_usage(rows)
        except (ValueError, OSError, IndexError) as e:
            log(f"Import: skipped {f.name}: {e}")
            f.rename(f.with_name(f.name + ".skipped"))
            return 0
        if b is not None:
            bills.append((f, b))
            return 0
        if usage is not None:
            intervals = usage.pop("_intervals", [])
            store.save_amber_days(usage, source="csv")
            store.save_csv_prices(intervals)
            est = sum(1 for v in usage.values() if v["estimated"])
            net = sum(v["import_cost"] + v["export_cost"] for v in usage.values()) / 100
            log(f"Import: {f.name}: Amber usage for {len(usage)} day{'' if len(usage) == 1 else 's'}, {min(usage)} to {max(usage)}, "
                f"net ${net:.2f}" + (f" ({est} days still have estimated reads)" if est else ""))
            f.rename(f.with_name(f.name + ".imported"))
            return 0
    try:
        days = parse_daily(read_rows(f))
    except (ValueError, zipfile.BadZipFile, ET.ParseError, OSError, KeyError, IndexError) as e:
        log(f"Import: skipped {f.name}: {e}")
        f.rename(f.with_name(f.name + ".skipped"))
        return 0
    n = store.save_imported_days(days, source=f"mySigen {f.name}")
    first, last = min(days), max(days)
    log(f"Import: {f.name}: {len(days)} days, {first} to {last} ({n} new or updated)")
    f.rename(f.with_name(f.name + ".imported"))
    return n


UPLOAD_MAX = 40 * 1024 * 1024
_import_lock = threading.Lock()


def safe_name(name):
    """A plain file name for an upload: no folders, only .csv or .xlsx."""
    base = re.sub(r"[^A-Za-z0-9 ._()+-]", "_", Path(str(name or "")).name).strip(" .")
    if Path(base).suffix.lower() not in (".csv", ".xlsx"):
        raise ValueError("only .csv (Amber usage, bills) and .xlsx or .csv (mySigen Energy export) files can be imported")
    return base[:120] or "upload.csv"


def import_upload(store, data_dir, name, data, log=print):
    """Save an uploaded file in the import folder and import it straight away.
    Returns {"ok", "file", "messages": [log lines], "days"}."""
    if len(data) > UPLOAD_MAX:
        raise ValueError("the file is larger than 40 MB")
    folder = Path(data_dir) / "import"
    folder.mkdir(parents=True, exist_ok=True)
    base = safe_name(name)
    stem, suf = Path(base).stem, Path(base).suffix
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = folder / f"{stem} (uploaded {stamp}){suf}"
    lines = []

    def note(msg):
        lines.append(msg)
        log(msg)
    with _import_lock:
        tmp = target.with_name("." + target.name + ".part")  # dot files are ignored by import_folder
        tmp.write_bytes(data)
        tmp.rename(target)
        days = import_folder(store, data_dir, log=note)
    ok = (target.with_name(target.name + ".imported")).exists()
    return {"ok": ok, "file": target.name, "messages": lines, "days": days}


def import_history(data_dir, limit=30):
    """Files already in the import folder: imported, skipped (with why, from the name) or waiting."""
    folder = Path(data_dir) / "import"
    if not folder.is_dir():
        return []
    out = []
    for f in folder.iterdir():
        if f.name.startswith("."):
            continue
        n = f.name
        state = "imported" if n.endswith(".imported") else "skipped" if n.endswith(".skipped") else (
            "waiting" if f.suffix.lower() in (".csv", ".xlsx") else None)
        if not state:
            continue
        st = f.stat()
        out.append({"name": re.sub(r"\.(imported|skipped)$", "", n), "state": state, "bytes": st.st_size,
                    "at": int(st.st_mtime)})
    return sorted(out, key=lambda x: -x["at"])[:limit]


def clean_bill(d, others=()):
    """A bill typed in on the Settings page, checked: {start, end, energy_cost, export_credit, avg_buy_c}.
    Raises ValueError {field: message} as its first argument."""
    errs, b = {}, {}
    for k in ("start", "end"):
        v = str(d.get(k) or "").strip()
        try:
            datetime.strptime(v, "%Y-%m-%d")
            b[k] = v
        except ValueError:
            errs[k] = "A date like 2026-09-30"
    for k, need, hi in (("energy_cost", True, 100000), ("export_credit", True, 100000), ("avg_buy_c", False, 500)):
        v = str(d.get(k) if d.get(k) is not None else "").strip().replace("$", "").replace(",", "")
        if v == "":
            if need:
                errs[k] = "Needed (0 if none)"
            b[k] = None if not need else 0.0
            continue
        try:
            x = float(v)
            if not 0 <= x <= hi:
                raise ValueError
            b[k] = round(x, 4)
        except ValueError:
            errs[k] = f"A number from 0 to {hi:,}"
    if "start" in b and "end" in b and b["end"] < b["start"]:
        errs["end"] = "Has to be on or after the start"
    if not errs:
        for o in others:
            if o["start"] <= b["end"] and b["start"] <= o["end"]:
                errs["start"] = f"Overlaps the bill for {o['start']} to {o['end']}"
                break
    if errs:
        raise ValueError(errs)
    return b
