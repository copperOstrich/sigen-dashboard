"""The Settings page: what each setting is, reading and writing sigen.env, and who may change it.

Settings are read once at start-up (sigen_collector.py), so the page saves to sigen.env and the
collector restarts itself. Changes are only accepted from the collector's own network (or the
addresses in SETTINGS_EDIT_FROM); from anywhere else the page is read-only and sensitive values
(keys, addresses, location) are never sent.
"""
import ipaddress
import os
import re
import socket
import struct
import time
from datetime import date
from pathlib import Path
from zoneinfo import ZoneInfo

PLANS_DIR = Path(__file__).resolve().parent / "plans"


def _s(key, group, label, help, kind="text", default="", **kw):
    return {"key": key, "group": group, "label": label, "help": help, "kind": kind, "default": default, **kw}


INV, PRICES, SITE, MONEY, CAR, CHECKS, COLLECTOR = (
    "Inverter", "Prices", "Weather and solar forecast", "Money", "Car and fuel", "Checks", "Collector")
BATTERY, APPL, BACKUP, MQTT = "Battery", "Appliances", "Backups", "Home Assistant (MQTT)"
DASH = "Dashboard"
NOTIFY = "Phone alerts"

ON_OFF = [["1", "On"], ["0", "Off"]]

SCHEMA = [
    # ---------------------------------------------------------------- inverter
    _s("SIGEN_SIMULATE", INV, "Simulator", "Run the built-in simulator instead of reading an inverter.",
       "choice", "0", options=[["0", "Off (read the inverter)"], ["1", "On (simulated data)"]]),
    _s("SIGEN_HOST", INV, "Inverter address", "The inverter's fixed IP address on your network.",
       "host", "", sensitive=True, placeholder="192.168.1.60"),
    _s("SIGEN_PORT", INV, "Modbus TCP port", "Almost always 502.", "int", "502", min=1, max=65535),
    _s("SIGEN_PLANT_UNIT", INV, "Plant unit id", "Modbus unit id of the plant (the whole system).",
       "int", "247", min=0, max=255),
    _s("SIGEN_INVERTER_UNIT", INV, "Inverter unit id", "Modbus unit id of the inverter; 0 skips battery cell "
       "and solar string detail.", "int", "1", min=0, max=255),
    _s("SIGEN_CHARGER_UNIT", INV, "AC charger", "auto searches for it, a number reads that Modbus unit, plant "
       "works it out from the inverter's figures (charger with no Modbus address), 0 = no charger.",
       "charger", "auto", placeholder="auto, plant, 0 or a unit id"),
    _s("POLL_SECONDS", INV, "Read every", "How often to read the inverter (2 seconds minimum).",
       "number", "5", min=2, max=300, unit="seconds"),
    # ---------------------------------------------------------------- prices
    _s("PRICE_PROVIDER", PRICES, "Price source", "Which retailer's prices to use, if keys for both are set.",
       "choice", "", options=[["", "Whichever has a key"], ["amber", "Amber Electric"],
                              ["localvolts", "LocalVolts"], ["none", "None"]]),
    _s("AMBER_API_KEY", PRICES, "Amber API key", "From app.amber.com.au/developers.", "secret"),
    _s("AMBER_SITE_ID", PRICES, "Amber site id", "Only if your Amber account has more than one site.",
       "text", "", sensitive=True, placeholder="first active site"),
    _s("LOCALVOLTS_API_KEY", PRICES, "LocalVolts API key", "localvolts.com, My Profile, API Key.", "secret"),
    _s("LOCALVOLTS_PARTNER_ID", PRICES, "LocalVolts Partner ID", "Same page as the API key.", "secret"),
    _s("LOCALVOLTS_NMI", PRICES, "LocalVolts NMI", "Only if the account has more than one meter.",
       "text", "", sensitive=True, placeholder="first on the account"),
    _s("AEMO_ENABLED", PRICES, "AEMO market data", "Wholesale prices, demand and the NEM map.",
       "choice", "1", options=ON_OFF),
    _s("AEMO_REGION", PRICES, "AEMO region", "Your region of the National Electricity Market.",
       "choice", "NSW1", options=[[r, r] for r in ("NSW1", "QLD1", "VIC1", "SA1", "TAS1")]),
    # ---------------------------------------------------------------- weather and solar
    _s("WEATHER_ENABLED", SITE, "Weather", "Weather and the solar forecast (Open-Meteo, free).",
       "choice", "1", options=ON_OFF),
    _s("SITE_LAT", SITE, "Latitude", "Where the panels are (in Google Maps, right-click your roof).",
       "number", "", sensitive=True, min=-90, max=90, placeholder="-33.87"),
    _s("SITE_LON", SITE, "Longitude", "", "number", "", sensitive=True, min=-180, max=180, placeholder="151.21"),
    _s("SITE_ADDRESS", SITE, "Or an address", "An address or suburb to look up once, instead of latitude "
       "and longitude.", "text", "", sensitive=True),
    _s("SOLAR_KWP", SITE, "Array size", "Total panel size, for a first forecast before it learns your system.",
       "number", "", min=0, max=1000, unit="kW"),
    _s("SOLAR_PLANES", SITE, "Roof faces", "Each face as tilt:azimuth:kW, comma separated; azimuth 0 = north, "
       "90 = east, 270 = west.", "planes", "", placeholder="22:90:6.6,22:270:6.6"),
    # ---------------------------------------------------------------- money
    _s("COMPARE_PLANS", MONEY, "Compare with", "The Default Market Offer for your network (or put plans.json "
       "in the data folder).", "plans", ""),
    _s("RETAILER_SUPPLY_C_DAY", MONEY, "Supply charge", "Your retailer's daily supply charge incl. GST, from your bill. "
       "If it has changed, give each rate from its date: 2026-05-10:108.96,2026-07-01:119.6", "dated", "",
       unit="c/day", placeholder="119.6, or date:rate,date:rate"),
    _s("RETAILER_FEE_MONTHLY", MONEY, "Monthly fee", "Any membership fee, e.g. Amber's.", "number", "",
       min=0, max=1000, unit="$/month"),
    _s("RETAILER_SINCE", MONEY, "With this retailer since", "Earlier days count towards payback but not "
       "the comparison.", "date", ""),
    _s("SYSTEM_COST", MONEY, "System cost", "What the solar and battery cost, for payback.", "number", "",
       min=0, max=1e7, unit="$"),
    _s("SYSTEM_INSTALLED", MONEY, "Switched on", "The day the system went in.", "date", ""),
    _s("GRID_CO2_KG_KWH", MONEY, "Grid emissions", "For the CO2 your solar avoided (History > Lifetime). Blank uses "
       "your state's official factor: NSW 0.64, VIC 0.78, QLD 0.67, SA 0.23.", "number", "",
       min=0, max=2, unit="kg CO2-e/kWh"),
    # ---------------------------------------------------------------- car and fuel
    _s("EV_MODEL", CAR, "Your EV", "", "text", "", placeholder="Tesla Model Y"),
    _s("EV_KWH_PER_100KM", CAR, "EV uses", "Energy use, for the fuel comparison.", "number", "",
       min=1, max=100, unit="kWh/100 km"),
    _s("COMPARE_VEHICLE", CAR, "Fuel car to compare", "", "text", "", placeholder="Toyota RAV4"),
    _s("COMPARE_L_PER_100KM", CAR, "Fuel car uses", "", "number", "", min=1, max=50, unit="L/100 km"),
    _s("FUEL_TYPE", CAR, "Fuel", "", "choice", "U91",
       options=[[f, f] for f in ("E10", "U91", "U95", "U98", "Diesel")]),
    _s("FUEL_RADIUS_KM", CAR, "Servos within", "Stations this far from home are averaged.", "number", "10",
       min=1, max=100, unit="km"),
    _s("FUEL_EXCLUDE_BRANDS", CAR, "Leave out brands", "Comma separated; clear it to include every brand.",
       "text", "Costco"),
    _s("FUEL_PRICE_C_L", CAR, "Fixed fuel price", "Used when there's no live price source.", "number", "",
       min=0, max=1000, unit="c/L"),
    _s("FUELCHECK_API_KEY", CAR, "NSW FuelCheck key", "Free from api.nsw.gov.au.", "secret"),
    _s("FUELCHECK_API_SECRET", CAR, "NSW FuelCheck secret", "", "secret"),
    _s("FUELWATCH_SUBURB", CAR, "WA FuelWatch suburb", "For live prices in WA instead of FuelCheck.",
       "text", "", sensitive=True),
    # ---------------------------------------------------------------- checks
    _s("INSULATION_WARN_MOHM", CHECKS, "Insulation warning below", "Healthy is about 0.5 to 0.8.", "number",
       "0.5", min=0.01, max=100, unit="MΩ"),
    _s("INSULATION_MIN_MOHM", CHECKS, "Insulation alarm below", "About where the inverter shuts down.",
       "number", "0.37", min=0.01, max=100, unit="MΩ"),
    _s("EXPORT_LIMIT_KW", CHECKS, "Export limit", "Your connection's export limit, for Solar limits. Blank = "
       "learned from where exports keep levelling off.", "number", "", min=0, max=1000, unit="kW",
       placeholder="learned"),
    # ---------------------------------------------------------------- dashboard
    _s("GRID_VIEW", DASH, "Grid panel style", "How The grid shows all five regions. Region tiles: a tile each, with "
       "how full each interconnector is. Nodes and wires: a map like Right now, coloured by price. Chain: the regions "
       "in a line as the grid connects them. On phones, nodes and wires and the chain become a table.",
       "choice", "tiles", options=[["tiles", "Region tiles"], ["map", "Nodes and wires"], ["chain", "Chain"]]),
    _s("TIME_FORMAT", DASH, "Time format", "How times show everywhere on the dashboard, whatever your browser's "
       "language would choose.", "choice", "12h", options=[["12h", "12-hour (6:30 pm)"], ["24h", "24-hour (18:30)"]]),
    _s("GOOD_TIME_SCALE", DASH, "Good time scale", "The indicator at the top of the dashboard says how good a time "
       "it is to use power, from what an extra kWh costs you now. Adaptive: cheap and dear are the cheapest quarter "
       "and dearest tenth of your own prices over the last fortnight. Fixed: the prices below.", "choice", "adaptive",
       options=[["adaptive", "Adaptive (from your own prices)"], ["fixed", "Fixed prices"]]),
    _s("GOOD_TIME_FIXED", DASH, "Fixed prices", "For the fixed scale: green under the first price, dear from the "
       "second, in c/kWh. Free is 3c or less and a spike $1 or more either way. Adaptive uses these too until "
       "there's a day of prices.", "goodfixed", "15,35", placeholder="15,35", unit="c/kWh"),
    _s("GOOD_TIME_GREEN", DASH, "Green means", "Cheap only, or cheap and mostly renewable: then a cheap time with "
       "less renewable power than the share below shows as normal.", "choice", "cost",
       options=[["cost", "Cheap"], ["renewables", "Cheap and renewable"]]),
    _s("GOOD_TIME_RENEWABLES", DASH, "Renewable share for green", "For Cheap and renewable: your retailer's "
       "renewables figure, or AEMO's for your region.", "number", "50", min=0, max=100, unit="%"),
    _s("UPDATE_CHECK", DASH, "Tell me about new versions", "Checks GitHub's public releases list twice a day and "
       "shows a notice when a newer collector is out. Nothing about your system is sent.", "choice", "on",
       options=[["on", "On"], ["off", "Off"]]),
    # ---------------------------------------------------------------- battery
    _s("BATTERY_WARRANTY_YEARS", BATTERY, "Warranty length", "From your battery's warranty, counted from the "
       "day the system was switched on (Money).", "number", "10", min=1, max=30, unit="years"),
    _s("BATTERY_WARRANTY_MWH", BATTERY, "Warranty energy limit", "Some warranties also end after this much "
       "energy has gone through the battery. Blank if yours doesn't say.", "number", "", min=0, max=10000, unit="MWh"),
    _s("BATTERY_RATED_CYCLES", BATTERY, "Rated cycles", "The cycle life on your battery's datasheet (SigenStor "
       "BAT modules: 10,000 full cycles at 25°C). Battery > Health shows how far through it you are and when it would "
       "be reached at your rate. Blank to hide.", "int", "10000", min=100, max=100000, unit="cycles"),
    _s("BATTERY_WARRANTY_SOH", BATTERY, "Warranted health", "The capacity the warranty promises at the end, "
       "e.g. 70.", "number", "", min=1, max=100, unit="%"),
    # ---------------------------------------------------------------- appliances
    _s("APPLIANCES", APPL, "Appliances", "For Best times to run appliances: each as name:kW:hours, comma separated.",
       "appliances", "Dishwasher:1.2:2,Washing machine:0.5:1.5,Dryer:2.5:1.5"),
    # ---------------------------------------------------------------- backups
    _s("BACKUPS_ENABLED", BACKUP, "Nightly backups", "A copy of the database each night, in the data folder's "
       "backups folder.", "choice", "1", options=ON_OFF),
    _s("BACKUP_TIME", BACKUP, "Back up at", "Local time, 24-hour.", "time", "02:30", placeholder="02:30"),
    _s("BACKUP_KEEP_DAILY", BACKUP, "Keep daily copies", "The most recent days.", "int", "7", min=1, max=90, unit="days"),
    _s("BACKUP_KEEP_WEEKLY", BACKUP, "Keep weekly copies", "One a week before that.", "int", "4", min=0, max=104,
       unit="weeks"),
    _s("BACKUP_DIR", BACKUP, "Backup folder", "Inside the container. Blank = backups in the data folder.", "text", "",
       placeholder="/data/backups"),
    # ---------------------------------------------------------------- targets
    _s("TARGET_SELF_SUFFICIENCY", "Targets", "Self-sufficiency target", "The share of your home and car's "
       "use that comes from your own solar and battery, each month. A percentage, or different ones for groups of "
       "months, like 12-2:90,3-11:70 (90% from December to February). Blank = none.", "target_self", "",
       placeholder="90", unit="% each month"),
    _s("TARGET_NET_MONTHLY", "Targets", "Monthly cost target", "The most you'd like History > Months' Net "
       "cost to be (energy bought less sold, before supply charges). Negative to aim for a credit: -50 means $50 "
       "ahead. Month ranges work too, like 12-2:-80,3-11:20. Blank = none.", "target_cost", "",
       placeholder="-50", unit="$ a month"),
    # ---------------------------------------------------------------- phone alerts
    _s("NTFY_TOPIC", NOTIFY, "Alerts topic", "Alerts go to the free ntfy app (iPhone or Android) as normal "
       "notifications, not texts. Generate a topic, save, then in the ntfy app tap + and subscribe to the same "
       "topic name (Show reveals it). Anyone who knows the name can read the alerts, so keep it private. "
       "Blank = no alerts.", "secret", "", generate=True),
    _s("NOTIFY_ON", NOTIFY, "Alert me about", "Comma separated, or all: alarms, strings, insulation, inverter "
       "(not answering for 10 minutes), backups (failing, or the disk filling up), feeds (prices, AEMO or "
       "weather failing for an hour), storm (a storm coming with the battery under half full).", "kinds", "all",
       placeholder="all"),
    _s("NOTIFY_WEEKLY", NOTIFY, "Weekly summary", "The week's solar, use, cost and spikes, plus anything "
       "still needing a look. A day and time like sun 18:00, or off.", "weekly", "off", placeholder="sun 18:00"),
    _s("NOTIFY_QUIET", NOTIFY, "Quiet hours", "Warnings arrive without a sound between these times; faults "
       "still make a sound. Like 22:00-07:00, or blank.", "quiet", "", placeholder="22:00-07:00"),
    _s("NTFY_SERVER", NOTIFY, "ntfy server", "Leave as https://ntfy.sh unless you run your own ntfy server.",
       "url", "https://ntfy.sh", sensitive=True),
    _s("NTFY_TOKEN", NOTIFY, "Access token", "Only for your own server, or an ntfy.sh account with a reserved "
       "topic.", "secret"),
    # ---------------------------------------------------------------- MQTT
    _s("MQTT_HOST", MQTT, "MQTT broker", "Your broker's address (e.g. Home Assistant's Mosquitto add-on). "
       "Blank = off.", "host", "", sensitive=True, placeholder="192.168.1.20"),
    _s("MQTT_PORT", MQTT, "Port", "", "int", "1883", min=1, max=65535),
    _s("MQTT_USERNAME", MQTT, "User name", "", "text", "", sensitive=True),
    _s("MQTT_PASSWORD", MQTT, "Password", "", "secret"),
    _s("MQTT_TOPIC", MQTT, "Topic", "Figures go to <topic>/state as one JSON message.", "text", "sigen-dashboard"),
    _s("MQTT_DISCOVERY_PREFIX", MQTT, "Home Assistant discovery", "Home Assistant's discovery prefix, so the "
       "sensors appear by themselves. Blank to skip.", "text", "homeassistant"),
    _s("MQTT_INTERVAL", MQTT, "Send every", "", "number", "10", min=2, max=3600, unit="seconds"),
    # ---------------------------------------------------------------- collector
    _s("TZ", COLLECTOR, "Time zone", "For when \"today\" starts.", "zone", "Australia/Sydney"),
    _s("RETENTION_DAYS", COLLECTOR, "Keep history for", "Days of minute-by-minute history.", "int", "800",
       min=30, max=10000, unit="days"),
    _s("SETTINGS_EDIT_FROM", COLLECTOR, "Settings can be changed from",
       "Blank = devices on the collector's own network. Or addresses and ranges, comma separated "
       "(192.168.1.0/24), or none to make this page read-only everywhere.", "cidrs", "",
       placeholder="the collector's own network"),
    _s("TRUSTED_HOSTS", COLLECTOR, "Also local when opened as",
       "Names, addresses or ranges, comma separated, that count as your home network when the dashboard is opened "
       "with them or reached from them (a Tailscale name and 100.64.0.0/10, say). Others that aren't local are view only.", "text", "",
       placeholder="private addresses, single names and .local only"),
    _s("CORS_ORIGINS", COLLECTOR, "Other sites that may read the data",
       "Websites, comma separated (https://example.com), allowed to read the dashboard's data from a "
       "browser. Not needed for the dashboard itself. Change in sigen.env.", "text", "", readonly=True),
    _s("HTTP_PORT", COLLECTOR, "Dashboard port", "Change in sigen.env or the container, so the dashboard "
       "can't be moved somewhere you can't reach.", "int", "8080", readonly=True),
    _s("DATA_DIR", COLLECTOR, "Data folder", "Set by the container.", "text", "", readonly=True),
]
BY_KEY = {s["key"]: s for s in SCHEMA}
# never offered on the page (set by the container or for development)
HIDDEN = {"SETTINGS_FILE", "WEB_DIR", "PATH", "HOME", "HOSTNAME", "LANG", "PYTHONUNBUFFERED"}


def plan_options():
    names = sorted(p.stem for p in PLANS_DIR.glob("*.json"))
    return [["", "No comparison"]] + [[n, n] for n in names]


# ---------------------------------------------------------------- the file
def parse_line(line):
    """(key, value) for a KEY=value line, or None. The same rules sigen_collector uses on start."""
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        return None
    key, value = line.split("=", 1)
    key, value = key.strip(), value.strip()
    if key.startswith("export "):
        key = key[7:].strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        value = value[1:-1]
    elif " #" in value:
        value = value.split(" #", 1)[0].rstrip()
    return key, value


# The file is split on "\n" only: str.splitlines() would also split on characters such as U+2028,
# which would let one setting's value start a new line with another setting in it.
def read_file(path):
    out = {}
    if path and Path(path).is_file():
        for line in Path(path).read_text(encoding="utf-8-sig").split("\n"):
            kv = parse_line(line)
            if kv:
                out[kv[0]] = kv[1]
    return out


def _fmt(value):
    if value == "":
        return ""
    if value != value.strip() or " #" in value or value[0] in "\"'" or "\t#" in value:
        return "'" + value + "'" if '"' in value else '"' + value + '"'
    return value


def write_file(path, changes):
    """Set each KEY in changes, keeping comments and order; new keys go at the end. Backs up first."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8-sig").split("\n") if path.is_file() else []
    if lines and lines[-1] == "":
        lines.pop()   # the file's final newline
    todo = dict(changes)
    out = []
    for line in lines:
        kv = parse_line(line)
        if kv and kv[0] in changes:
            if kv[0] in todo:
                raw = line.split("=", 1)[1].strip()
                note = ""  # keep a trailing "  # comment" on the line
                if raw[:1] not in ("'", '"') and " #" in raw:
                    v = raw.split(" #", 1)[0]
                    note = raw[len(v.rstrip()):]
                out.append(f"{kv[0]}={_fmt(todo.pop(kv[0]))}{note}")
            # a key repeated further down: drop it, or it would win over the new value
            continue
        out.append(line)
    if todo:
        if out and out[-1].strip():
            out.append("")
        out.append("# Added from the dashboard's Settings page")
        out += [f"{k}={_fmt(v)}" for k, v in todo.items()]
    text = "\n".join(out) + "\n"
    if path.is_file():
        bak = path.with_name(path.name + ".bak")
        bak.write_bytes(path.read_bytes())
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        # sigen.env mounted into the container on its own can't be replaced, only rewritten
        tmp.unlink(missing_ok=True)
        path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- checking values
def validate(key, value, all_values=None):
    """Clean value, or raises ValueError with a message for the page."""
    s = BY_KEY.get(key)
    value = (value or "").strip()
    if value.splitlines() not in ([value], []) or any(ord(ch) < 32 or 0x7f <= ord(ch) < 0xa0 for ch in value):
        raise ValueError("Must be on one line, with no control characters")
    if len(value) > 2000:
        raise ValueError("Too long")
    if '"' in value and "'" in value:
        raise ValueError("Can't contain both kinds of quote mark")
    if not s or value == "":
        return value
    k = s["kind"]

    def num(v, integer=False):
        try:
            n = int(v) if integer else float(v)
        except ValueError:
            raise ValueError("Must be a whole number" if integer else "Must be a number")
        if "min" in s and n < s["min"]:
            raise ValueError(f"Must be at least {s['min']:g}")
        if "max" in s and n > s["max"]:
            raise ValueError(f"Must be at most {s['max']:g}")
        return n

    if k == "int":
        num(value, True)
    elif k == "number":
        num(value)
    elif k == "choice":
        if value not in [o[0] for o in s["options"]]:
            raise ValueError("Pick one of the options")
    elif k == "plans":
        if value.lower() not in [o[0] for o in plan_options()]:
            raise ValueError("Pick one of the options")
        value = value.lower()
    elif k == "date":
        try:
            date.fromisoformat(value)
        except ValueError:
            raise ValueError("Must be a date, YYYY-MM-DD")
    elif k == "host":
        if not re.fullmatch(r"[A-Za-z0-9.\-:]+", value):
            raise ValueError("Must be an IP address or host name")
    elif k == "charger":
        if value.lower() in ("auto", "plant"):
            value = value.lower()
        else:
            try:
                n = int(value)
            except ValueError:
                raise ValueError("auto, plant, 0 or a unit id")
            if not 0 <= n <= 247:
                raise ValueError("A unit id is 0 to 247")
    elif k == "planes":
        for p in value.split(","):
            parts = p.strip().split(":")
            try:
                t, a, kw = (float(x) for x in parts)
            except ValueError:
                raise ValueError(f"'{p.strip()}' isn't tilt:azimuth:kW")
            if not (0 <= t <= 90 and -360 <= a <= 360 and 0 < kw <= 1000):
                raise ValueError(f"'{p.strip()}': tilt 0-90, azimuth 0-360, kW above 0")
    elif k == "dated":
        try:
            for part in value.split(","):
                part = part.strip()
                v = part.split(":", 1)[1] if ":" in part else part
                if ":" in part:
                    date.fromisoformat(part.split(":", 1)[0].strip())
                if not 0 <= float(v) <= 10000:
                    raise ValueError
        except (ValueError, IndexError):
            raise ValueError("A number, or date:value pairs like 2026-05-10:108.96,2026-07-01:119.6")
    elif k == "time":
        m = re.fullmatch(r"(\d{1,2}):(\d{2})", value)
        if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
            raise ValueError("A time like 02:30")
        value = f"{int(m.group(1)):02d}:{m.group(2)}"
    elif k == "appliances":
        for part in value.split(","):
            bits = [b.strip() for b in part.split(":")]
            try:
                ok = len(bits) == 3 and bits[0] and 0 < float(bits[1]) <= 50 and 0 < float(bits[2]) <= 24
            except ValueError:
                ok = False
            if not ok:
                raise ValueError(f"'{part.strip()}' isn't name:kW:hours")
    elif k == "secret" and key == "NTFY_TOPIC":
        if not re.fullmatch(r"[A-Za-z0-9_-]{12,64}", value):
            raise ValueError("12 to 64 letters, digits, - or _ (Generate makes one)")
    elif k == "goodfixed":
        from goodtime import parse_fixed
        a, b = parse_fixed(value)
        value = f"{a:g},{b:g}"
    elif k in ("target_self", "target_cost"):
        from targets import check
        check(value, "self" if k == "target_self" else "cost")
    elif k == "kinds":
        from notify import KINDS
        bad = [x.strip() for x in value.lower().split(",") if x.strip() not in KINDS + ("all", "none")]
        if bad:
            raise ValueError(f"Not one of the choices: {', '.join(bad)}")
    elif k == "weekly":
        from notify import parse_weekly
        parse_weekly(value)
        value = value.lower()
    elif k == "quiet":
        from notify import parse_quiet
        parse_quiet(value)
    elif k == "url":
        if not re.fullmatch(r"https?://[A-Za-z0-9.\-:]+(/[A-Za-z0-9._~/-]*)?", value):
            raise ValueError("A web address like https://ntfy.sh")
        value = value.rstrip("/")
    elif k == "zone":
        try:
            ZoneInfo(value)
        except Exception:
            raise ValueError("Not a time zone name, e.g. Australia/Sydney")
    elif k == "cidrs":
        if value.lower() == "none":
            return "none"
        for c in value.split(","):
            try:
                ipaddress.ip_network(c.strip(), strict=False)
            except ValueError:
                raise ValueError(f"'{c.strip()}' isn't an address or range")
    return value


def check_together(values):
    """Errors that need more than one setting. values = what the settings will be after saving."""
    errs = {}
    if values.get("SIGEN_SIMULATE", "0") != "1" and not values.get("SIGEN_HOST"):
        errs["SIGEN_HOST"] = "Needed unless the simulator is on"
    try:
        w = float(values.get("INSULATION_WARN_MOHM") or 0.5)
        m = float(values.get("INSULATION_MIN_MOHM") or 0.37)
        if w < m:
            errs["INSULATION_WARN_MOHM"] = "Should be at or above the alarm level"
    except ValueError:
        pass
    if bool(values.get("SITE_LAT")) != bool(values.get("SITE_LON")):
        errs["SITE_LON" if values.get("SITE_LAT") else "SITE_LAT"] = "Set both latitude and longitude"
    return errs


# ---------------------------------------------------------------- who may change settings
_nets = {"at": 0, "nets": None}


def connected_networks():
    """The networks this machine (or container) sits on directly, from the routing table (Linux)."""
    if time.time() - _nets["at"] < 60:
        return _nets["nets"]
    nets = None
    try:
        with open("/proc/net/route") as f:
            rows = f.read().splitlines()[1:]
        nets = []
        for row in rows:
            c = row.split()
            if len(c) < 8 or int(c[2], 16) != 0:  # only routes without a gateway: the local networks
                continue
            dest = socket.inet_ntoa(struct.pack("<L", int(c[1], 16)))
            mask = socket.inet_ntoa(struct.pack("<L", int(c[7], 16)))
            if mask == "0.0.0.0":
                continue
            nets.append(ipaddress.ip_network(f"{dest}/{mask}", strict=False))
    except (OSError, ValueError):
        nets = None
    # IPv6 local networks too (not link-local or loopback), so IPv6 devices at home can edit settings
    try:
        with open("/proc/net/ipv6_route") as f:
            for row in f.read().splitlines():
                c = row.split()
                if len(c) < 10 or int(c[1], 16) in (0, 128) or int(c[4], 16) != 0:
                    continue  # default route, host routes and routes through a gateway
                if c[9] == "lo":
                    continue
                addr = ipaddress.IPv6Address(bytes.fromhex(c[0]))
                if addr.is_link_local or addr.is_multicast:
                    continue
                nets = (nets or []) + [ipaddress.ip_network(f"{addr}/{int(c[1], 16)}", strict=False)]
    except (OSError, ValueError):
        pass
    _nets.update(at=time.time(), nets=nets)
    return nets


def access(client, rule):
    """(may_edit, why) for a request from address `client`. Forwarded-for headers are never trusted."""
    try:
        ip = ipaddress.ip_address(client)
        if ip.version == 6 and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
    except ValueError:
        return False, "your address couldn't be read"
    rule = (rule or "").strip()
    if rule.lower() in ("none", "off"):
        return False, "changing settings from the dashboard is turned off (Settings can be changed from = none)"
    if rule:
        ok = any(ip in ipaddress.ip_network(c.strip(), strict=False) for c in rule.split(",") if c.strip())
        return ok, "" if ok else f"your address ({ip}) isn't in the addresses allowed to change settings"
    if ip.is_loopback:
        return True, ""
    nets = connected_networks()
    if nets is None:  # not Linux: fall back to private addresses
        ok = ip.is_private or ip.is_link_local
    else:
        ok = any(ip in n for n in nets if n.version == ip.version)
    return ok, "" if ok else f"you're not on the collector's home network (your address is {ip})"


# ---------------------------------------------------------------- what the page gets
def describe(file_path, file_values, container_env, live_env, editable, hide_all=False):
    """Every setting with its current value and where it came from; masked unless `editable`.
    hide_all: through a public web address, every value is hidden, not just the sensitive ones."""
    def entry(s, key):
        if key in file_values:
            value, source = file_values[key], "file"
        elif container_env.get(key) not in (None, ""):
            value, source = container_env[key], "container"
        else:
            value, source = (live_env.get(key) or s.get("default", "")), "default"
        e = {k: v for k, v in s.items() if k != "group"}
        if s["kind"] == "plans":
            e["kind"], e["options"] = "choice", plan_options()
        e.update(value=value, source=source)
        if s["kind"] == "secret":
            e["set"] = bool(value)
            e["hint"] = ("•••• " + value[-4:] if len(value) >= 8 else "••••") if (value and editable) else ""
            e["value"] = None
        elif (s.get("sensitive") and not editable) or (hide_all and value not in (None, "")):
            e["set"], e["value"], e["masked"] = bool(value), None, True
        return e

    groups = []
    for s in SCHEMA:
        if not groups or groups[-1]["name"] != s["group"]:
            groups.append({"name": s["group"], "settings": []})
        groups[-1]["settings"].append(entry(s, s["key"]))
    other = [{"key": k, "value": v if editable else None, "set": bool(v), "masked": not editable}
             for k, v in file_values.items() if k not in BY_KEY and k not in HIDDEN]
    return {"editable": editable, "file": str(file_path) if editable else Path(file_path).name,
            "groups": groups, "other": other}
