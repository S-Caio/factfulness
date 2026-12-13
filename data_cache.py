"""Local on-disk cache of every indicator used by the dashboard.

Each (series, db) pair is stored as a long-format DataFrame (economy, year, value)
covering all economies (aggregates included) and all years. Charts read from this
cache instead of the live API; a background thread refreshes stale files on startup.

Most series come from the World Bank API (db = a World Bank database id). Series the
World Bank does not publish come from other official sources and use db=EXTERNAL_DB
(see EXTERNAL_SERIES); they are stored the same way, keyed by World Bank economy codes.

Usage:
    python data_cache.py           # download missing / stale indicators
    python data_cache.py --force   # re-download everything
"""
import argparse
import io
import json
import logging
import os
import tempfile
import threading
import time
from datetime import datetime, timezone

import pandas as pd
import requests

log = logging.getLogger("data_cache")

API_BASE = "https://api.worldbank.org/v2"
PER_PAGE = 20000   # ~one request per indicator (~17.5k rows); the API rejects larger pages
TIMEOUT = 120

# On Fly.io WB_CACHE_DIR points at a persistent volume (see fly.toml); locally it is unset.
CACHE_DIR = os.environ.get("WB_CACHE_DIR") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "data_cache")
MANIFEST_PATH = os.path.join(CACHE_DIR, "manifest.json")
ECONOMIES_KEY = "__economies__"
DEFAULT_MAX_AGE_DAYS = float(os.environ.get("WB_CACHE_MAX_AGE_DAYS", 30))

# Every (series code, World Bank database id) used in pages/*.py
INDICATORS = [
    # Economy
    ("NY.GDP.PCAP.PP.KD", 2),
    ("SL.GDP.PCAP.EM.KD", 2),   # labour productivity: GDP per person employed
    ("FP.CPI.TOTL.ZG", 2),
    ("SL.UEM.TOTL.ZS", 2),
    ("PA.NUS.FCRF", 2),
    ("GC.DOD.TOTL.GD.ZS", 2),
    ("BN.CAB.XOKA.CD", 2),
    ("SI.POV.GINI", 2),
    ("SI.POV.UMIC", 2),
    # Environment
    ("EN.GHG.CO2.MT.CE.AR5", 2),
    ("EN.GHG.CO2.PC.CE.AR5", 2),
    ("NY.GDP.MKTP.CD", 2),
    ("NY.GDP.PCAP.CD", 2),
    ("EG.ELC.RNEW.ZS", 2),
    ("EN.GHG.CH4.MT.CE.AR5", 2),
    ("AG.LND.FRST.ZS", 2),
    ("EN.ATM.PM25.MC.ZS", 2),
    ("ER.PTD.TOTL.ZS", 2),
    # Health
    ("SP.DYN.LE00.IN", 2),
    ("SN.ITK.DEFC.ZS", 2),
    ("SH.DYN.MORT", 2),
    ("SH.IMM.MEAS", 2),
    ("SH.IMM.IDPT", 2),
    ("SH.STA.OWAD.ZS", 14),
    # Social
    ("SE.XPD.TOTL.GD.ZS", 2),
    ("SE.SEC.CUAT.UP.ZS", 2),
    ("HD.HCI.LAYS", 63),
    ("SH.STA.SMSS.ZS", 2),
    ("EG.ELC.ACCS.ZS", 2),
    ("SP.POP.TOTL", 2),
    ("SP.DYN.TFRT.IN", 2),
    ("SP.POP.DPND.OL", 2),
    ("SG.GEN.PARL.ZS", 2),
    ("GD_WBL_OVL_LAW", 2),
    ("GD_WBL_OVL_SFR", 2),
    ("GD_WBL_OVL_ENF", 2),
    # Women, Business and the Law: the ten topic scores behind each pillar (Gender Statistics, db 14)
    *[(f"GD_WBL_{topic}_{pillar}_T", 14)
      for pillar in ("LAW", "SFR", "ENF")
      for topic in ("SAF", "MOB", "WRK", "PAY", "MAR", "PAR", "CHC", "ENT", "AST", "PEN")],
    ("SL.EMP.WORK.FE.ZS", 14),
    # Social: Worldwide Governance Indicators (db 3) - for each of the six dimensions the 0-100
    # score, the bounds of its 90% confidence interval, and the number of sources behind it
    *[(f"GOV_WGI_{dim}.{stat}", 3)
      for dim in ("VA", "PV", "GE", "RQ", "RL", "CC")
      for stat in ("SC", "SC_LB", "SC_UB", "SR")],
]

_mem = {}                     # key -> DataFrame (in-memory copy of disk cache)
_mem_lock = threading.Lock()  # guards _mem and manifest writes
_api_lock = threading.Lock()  # one World Bank request at a time
_refresh_started = False


def _key(series, db):
    return f"{series}__db{db}"


def _path(key):
    return os.path.join(CACHE_DIR, f"{key}.pkl")


def _read_manifest():
    try:
        with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _retry_locked(action, attempts=10, delay=0.5):
    """Run a file operation, retrying while Windows reports the file in use (another server
    process reading the cache, or OneDrive syncing it). Those locks last well under a second."""
    for attempt in range(attempts):
        try:
            return action()
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(delay)


def _write_atomic(df, key):
    os.makedirs(CACHE_DIR, exist_ok=True)
    tmp = f"{_path(key)}.{os.getpid()}.tmp"   # per process: two writers never share a temp file
    _retry_locked(lambda: df.to_pickle(tmp))
    _retry_locked(lambda: os.replace(tmp, _path(key)))
    with _mem_lock:
        manifest = _read_manifest()
        manifest[key] = datetime.now(timezone.utc).isoformat()
        tmp_m = f"{MANIFEST_PATH}.{os.getpid()}.tmp"
        with open(tmp_m, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, sort_keys=True)
        _retry_locked(lambda: os.replace(tmp_m, MANIFEST_PATH))
        _mem[key] = df


class WorldBankAPIError(RuntimeError):
    """The World Bank API answered, but with an error message instead of data."""


def _get_page(path, params):
    """GET one page from the World Bank API, retrying transient failures."""
    last_err = None
    for attempt in range(3):
        try:
            with _api_lock:
                resp = requests.get(f"{API_BASE}/{path}", params=params, timeout=TIMEOUT)
            if 400 <= resp.status_code < 500 and resp.status_code != 429:
                # Bad request / unknown indicator: retrying will not help
                raise WorldBankAPIError(f"{path}: HTTP {resp.status_code}")
            resp.raise_for_status()
            payload = resp.json()
            if not isinstance(payload, list) or len(payload) < 2:
                raise WorldBankAPIError(f"{path}: {payload}")
            return payload[0], payload[1] or []
        except WorldBankAPIError:
            raise
        except (requests.RequestException, ValueError) as exc:
            last_err = exc
            time.sleep(2.0 * (attempt + 1))
    raise last_err


def _get_json(path, params):
    """GET all rows of a World Bank API endpoint (normally a single big page)."""
    params = {"format": "json", "per_page": PER_PAGE, **params}
    meta, rows = _get_page(path, {**params, "page": 1})
    for page in range(2, int(meta.get("pages", 1)) + 1):
        rows += _get_page(path, {**params, "page": page})[1]
    return rows


def _fetch_countries():
    return _get_json("country", {})


def _source_name_to_id(db):
    """Economy name -> code as spelled in a specific database (e.g. 'Nauru' in db 63)."""
    with _api_lock:
        resp = requests.get(f"{API_BASE}/sources/{db}/country",
                            params={"format": "json", "per_page": PER_PAGE}, timeout=TIMEOUT)
    resp.raise_for_status()
    mapping = {}
    for source in resp.json().get("source", []):
        for concept in source.get("concept", []):
            for var in concept.get("variable", []):
                mapping[var["value"]] = var["id"]
    return mapping


def download_series(series, db=2):
    """Download one indicator for all economies and years (one request) and store it."""
    rows = _get_json(f"country/all/indicator/{series}", {"source": db})
    # Some rows (income groups, Kosovo, Nauru in db 63...) have no ISO3 code:
    # resolve via 2-letter id, then via the database's own economy names.
    iso2_to_id = {c["iso2Code"]: c["id"] for c in _country_list()}
    name_to_id = None
    records = []
    for r in rows:
        code = r.get("countryiso3code") or iso2_to_id.get(r["country"]["id"])
        if not code:
            if name_to_id is None:
                try:
                    name_to_id = _source_name_to_id(db)
                except (requests.RequestException, ValueError):
                    name_to_id = {}
            code = name_to_id.get(r["country"]["value"])
        if code and str(r.get("date", "")).isdigit():
            records.append((code, int(r["date"]), r.get("value")))
    long = pd.DataFrame(records, columns=["economy", "year", "value"])
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long = (long.drop_duplicates(["economy", "year"])
                .sort_values(["economy", "year"]).reset_index(drop=True))
    _write_atomic(long, _key(series, db))
    return long


_countries_raw = None


def _country_list():
    global _countries_raw
    if _countries_raw is None:
        _countries_raw = _fetch_countries()
    return _countries_raw


def download_economies():
    """Download economy metadata (names, aggregate flag, region and income group)."""
    global _countries_raw
    _countries_raw = _fetch_countries()
    eco = pd.DataFrame(
        {
            "name": [c["name"] for c in _countries_raw],
            "aggregate": [c["region"]["value"] == "Aggregates" for c in _countries_raw],
            "region": [c["region"]["value"].strip() for c in _countries_raw],
            "income": [c["incomeLevel"]["value"].strip() for c in _countries_raw],
        },
        index=pd.Index([c["id"] for c in _countries_raw], name="economy"),
    )
    _write_atomic(eco, ECONOMIES_KEY)
    return eco


def _load(key, downloader):
    with _mem_lock:
        if key in _mem:
            return _mem[key]
    if os.path.exists(_path(key)):
        df = pd.read_pickle(_path(key))
        with _mem_lock:
            _mem[key] = df
        return df
    log.info("Cache miss for %s, downloading on demand", key)
    return downloader()


def get_series(series, db=2):
    """Long DataFrame (economy, year, value) for a series; downloads if not cached."""
    if db == EXTERNAL_DB:
        return _load(_key(series, db), lambda: download_external(series))
    return _load(_key(series, db), lambda: download_series(series, db))


# ---------------------------------------------------------------------------
# Non-World Bank sources
# ---------------------------------------------------------------------------
EXTERNAL_DB = "ext"

OECD_SDMX = "https://sdmx.oecd.org/public/rest/data"
IMF_SDMX = "https://api.imf.org/external/sdmx/2.1/data"
SDMX_CSV = "application/vnd.sdmx.data+csv;version=1.0.0"

# Source economy codes that differ from the World Bank's
_ECONOMY_ALIASES = {"EA20": "EMU"}   # OECD euro area (20 members) -> WB "Euro area"

# Where OECD and IMF both have a country, their yields are spliced year by year only if
# they agree on the overlapping years (mean absolute gap, in percentage points). Otherwise
# they measure different bonds, so a splice would create jumps: only the primary is used.
_SPLICE_TOLERANCE_PP = 0.5

# OECD "long-term interest rates" that are not market bond yields: dropped entirely.
_OECD_EXCLUDED = {
    # Brazil's series is the TJLP, the BNDES lending rate the government sets each quarter
    "BRA",
}

# A market yield moves almost every month. From 1990 on, a country-year whose monthly
# value changed this few times is a stale quote (e.g. Lithuania stuck at 2.88% since
# 2023, Bulgaria's barely traded ECB benchmark) and is dropped. Earlier decades are kept:
# yields really were sticky then, under regulated rates.
_STALE_MAX_MONTHLY_CHANGES = 3
_STALE_CHECK_FROM = 1990

# Brazil: daily rates of the Treasury's fixed-rate coupon bonds (NTN-F), open data.
TESOURO_DIRETO_CSV = (
    "https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/"
    "resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv"
)
# Before 2007 the longest NTN-F had only 3-6 years left: too short to stand in for a 10-year yield.
_MIN_BENCHMARK_YEARS = 7


def _get_csv(url, params=None, headers=None, **read_csv_kwargs):
    """GET a CSV with retries; returns a DataFrame."""
    last_err = None
    for attempt in range(3):
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=TIMEOUT)
        except requests.RequestException as exc:
            last_err = exc
        else:
            if 400 <= resp.status_code < 500 and resp.status_code != 429:
                resp.raise_for_status()   # bad request: retrying will not help
            try:
                resp.raise_for_status()
                return pd.read_csv(io.StringIO(resp.text), low_memory=False, **read_csv_kwargs)
            except (requests.RequestException, ValueError) as exc:
                last_err = exc
        time.sleep(2.0 * (attempt + 1))
    raise last_err


def _to_long(df, economy_col, year_col, value_col):
    out = pd.DataFrame({
        "economy": df[economy_col].astype(str).replace(_ECONOMY_ALIASES),
        "year": pd.to_numeric(df[year_col], errors="coerce"),
        "value": pd.to_numeric(df[value_col], errors="coerce"),
    }).dropna()
    out["year"] = out["year"].astype(int)
    return out.drop_duplicates(["economy", "year"])


def _oecd_irlt(freq):
    return _get_csv(
        f"{OECD_SDMX}/OECD.SDD.STES,DSD_STES@DF_FINMARK,/.{freq}.IRLT......",
        params={"startPeriod": "1950", "dimensionAtObservation": "AllDimensions", "format": "csvfile"},
    )


def _stale_years(monthly):
    """(economy, year) pairs whose monthly yield barely moved; see _STALE_MAX_MONTHLY_CHANGES."""
    m = monthly.assign(economy=monthly["REF_AREA"].replace(_ECONOMY_ALIASES),
                       year=monthly["TIME_PERIOD"].str[:4].astype(int),
                       value=pd.to_numeric(monthly["OBS_VALUE"], errors="coerce"))
    m = m.dropna(subset=["value"]).sort_values(["economy", "TIME_PERIOD"])
    m["changed"] = m.groupby("economy")["value"].diff().ne(0)   # first month counts as a change
    per_year = m.groupby(["economy", "year"]).agg(months=("changed", "size"), changes=("changed", "sum"))
    stale = per_year[(per_year["months"] >= 6)
                     & (per_year["changes"] <= _STALE_MAX_MONTHLY_CHANGES)
                     & (per_year.index.get_level_values("year") >= _STALE_CHECK_FROM)]
    return set(stale.index)


def _oecd_long_term_rates():
    """OECD long-term interest rates: yields on 10-year government bonds, annual average (%).

    Returns (frame, stale): stale (economy, year) pairs are already removed from the frame
    and are returned so the same years can be dropped from other sources (which often
    carry the same stale quote)."""
    annual = _to_long(_oecd_irlt("A"), "REF_AREA", "TIME_PERIOD", "OBS_VALUE")
    annual = annual[~annual["economy"].isin(_OECD_EXCLUDED)]
    stale = _stale_years(_oecd_irlt("M"))
    keep = [(e, y) not in stale for e, y in zip(annual["economy"], annual["year"])]
    return annual[keep], stale


def _brazil_treasury_10y():
    """Brazil: yearly average yield of the NTN-F (Tesouro Prefixado com Juros Semestrais)
    whose maturity is closest to 10 years on each day, from the National Treasury (% a year)."""
    df = _get_csv(TESOURO_DIRETO_CSV, sep=";", decimal=",")
    df = df[df["Tipo Titulo"] == "Tesouro Prefixado com Juros Semestrais"]
    date = pd.to_datetime(df["Data Base"], dayfirst=True)
    years_left = (pd.to_datetime(df["Data Vencimento"], dayfirst=True) - date).dt.days / 365.25
    daily = (pd.DataFrame({"date": date, "years_left": years_left, "value": df["Taxa Compra Manha"]})
             .assign(dist=lambda d: (d["years_left"] - 10).abs())
             .sort_values("dist").groupby("date").head(1))
    yearly = daily.groupby(daily["date"].dt.year).agg(value=("value", "mean"), years_left=("years_left", "median"))
    yearly = yearly[(yearly["years_left"] >= _MIN_BENCHMARK_YEARS)
                    & (yearly.index < datetime.now().year)]   # complete years only, like the others
    return pd.DataFrame({"economy": "BRA", "year": yearly.index.astype(int), "value": yearly["value"].values})


def _imf_government_bond_yields():
    """IMF Monetary and Financial Statistics (successor of IFS): government bond yield, annual (%)."""
    df = _get_csv(
        f"{IMF_SDMX}/IMF.STA,MFS_IR/.S13BOND_RT_PT_A_PT.A",
        params={"startPeriod": "1950"},
        headers={"Accept": SDMX_CSV},
    )
    return _to_long(df, "COUNTRY", "TIME_PERIOD", "OBS_VALUE")


def _merge_sources(primary, secondary, primary_name, secondary_name):
    """Combine two long frames of the same concept, preferring `primary` (see _SPLICE_TOLERANCE_PP)."""
    p = primary.set_index(["economy", "year"])["value"]
    s = secondary.set_index(["economy", "year"])["value"]
    parts = []
    for eco in sorted(set(primary["economy"]) | set(secondary["economy"])):
        pe = p.xs(eco) if eco in p.index.get_level_values(0) else pd.Series(dtype=float)
        se = s.xs(eco) if eco in s.index.get_level_values(0) else pd.Series(dtype=float)
        if se.empty:
            chosen = [(pe, primary_name)]
        elif pe.empty:
            chosen = [(se, secondary_name)]
        else:
            overlap = pe.index.intersection(se.index)
            gap = (pe[overlap] - se[overlap]).abs().mean() if len(overlap) else 0.0
            if gap <= _SPLICE_TOLERANCE_PP:
                chosen = [(pe, primary_name), (se[se.index.difference(pe.index)], secondary_name)]
            else:
                # Different instrument (e.g. IMF reports Iceland's indexed bonds): keep the benchmark
                chosen = [(pe, primary_name)]
        for vals, name in chosen:
            if not vals.empty:
                parts.append(pd.DataFrame({"economy": eco, "year": vals.index.astype(int),
                                           "value": vals.values, "source": name}))
    return pd.concat(parts, ignore_index=True)


def download_government_bond_yields():
    """Long-term government bond yields (%): OECD 10-year yields, gaps filled from the IMF;
    national sources replace both for the countries the OECD gets wrong (see _OECD_EXCLUDED)."""
    oecd, stale = _oecd_long_term_rates()
    merged = _merge_sources(oecd, _imf_government_bond_yields(), "OECD", "IMF")
    merged = merged[[(e, y) not in stale for e, y in zip(merged["economy"], merged["year"])]]
    national = _brazil_treasury_10y().assign(source="Tesouro Nacional")
    merged = pd.concat([merged[~merged["economy"].isin(national["economy"])], national], ignore_index=True)
    known = set(get_economies().index)
    return merged[merged["economy"].isin(known)]


def download_government_expenditure():
    """General government total expenditure (% of GDP), IMF World Economic Outlook.

    WEO runs several years into the future: each country's series is cut at its
    LATEST_ACTUAL_ANNUAL_DATA so projections never show as data. Fiscal-year labels
    ("FY2024/25") are read as their first calendar year, which can drop one actual
    year but never lets a projection through. Rows without the marker (only IMF
    country-group aggregates) are dropped."""
    df = _get_csv(f"{IMF_SDMX}/IMF.RES,WEO/.GGX_NGDP.A", headers={"Accept": SDMX_CSV})
    last_actual = pd.to_numeric(
        df["LATEST_ACTUAL_ANNUAL_DATA"].astype(str).str.extract(r"(\d{4})")[0], errors="coerce")
    df = df[pd.to_numeric(df["TIME_PERIOD"], errors="coerce") <= last_actual]
    out = _to_long(df, "COUNTRY", "TIME_PERIOD", "OBS_VALUE").assign(source="IMF WEO")
    return out[out["economy"].isin(set(get_economies().index))]


# series code (our own; not a World Bank code) -> downloader returning (economy, year, value[, source])
EXTERNAL_SERIES = {
    "GOV.BOND.YLD.LT": download_government_bond_yields,
    "GOV.EXP.GDP": download_government_expenditure,
}


def download_external(series):
    """Download a non-World Bank series (see EXTERNAL_SERIES) and store it in the cache."""
    try:
        downloader = EXTERNAL_SERIES[series]
    except KeyError:
        raise ValueError(f"Unknown external series {series!r}") from None
    long = downloader().sort_values(["economy", "year"]).reset_index(drop=True)
    _write_atomic(long, _key(series, EXTERNAL_DB))
    return long


def get_economies():
    """DataFrame indexed by economy code with columns name, aggregate, region, income."""
    eco = _load(ECONOMIES_KEY, download_economies)
    if "region" not in eco.columns:
        # Cached before region and income group were stored: fetch the metadata again once
        try:
            eco = download_economies()
        except (WorldBankAPIError, requests.RequestException, ValueError):
            log.warning("Could not refresh economy metadata; region and income group unavailable")
    return eco


def _age_days(manifest, key):
    ts = manifest.get(key)
    if not ts or not os.path.exists(_path(key)):
        return float("inf")
    return (datetime.now(timezone.utc) - datetime.fromisoformat(ts)).total_seconds() / 86400


def refresh_all(max_age_days=DEFAULT_MAX_AGE_DAYS, force=False):
    """Re-download every cached item that is missing or older than max_age_days."""
    manifest = _read_manifest()
    jobs = [(ECONOMIES_KEY, download_economies)] + [
        (_key(s, db), (lambda s=s, db=db: download_series(s, db))) for s, db in INDICATORS
    ] + [
        (_key(s, EXTERNAL_DB), (lambda s=s: download_external(s))) for s in EXTERNAL_SERIES
    ]
    stale = [(k, fn) for k, fn in jobs if force or _age_days(manifest, k) > max_age_days]
    if not stale:
        log.info("World Bank cache is fresh (%d items)", len(jobs))
        return
    log.info("Refreshing %d/%d World Bank cache items", len(stale), len(jobs))
    for i, (key, fn) in enumerate(stale, 1):
        try:
            fn()
            log.info("[%d/%d] refreshed %s", i, len(stale), key)
        except Exception as exc:  # keep stale copy, carry on with the rest
            log.warning("[%d/%d] failed to refresh %s: %s", i, len(stale), key, exc)
    log.info("World Bank cache refresh finished")


# Kept outside CACHE_DIR: on a persistent volume, a lock left by a killed process
# would survive the restart and block the next refresh until it expires.
LOCK_PATH = os.path.join(tempfile.gettempdir(), "wb_cache_refresh.lock")
LOCK_STALE_SECONDS = 3600


def _acquire_refresh_lock():
    """Cross-process lock so only one process (e.g. debug reloader parent vs child,
    or several server workers) refreshes at a time. Stale locks expire after 1h."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    try:
        if time.time() - os.path.getmtime(LOCK_PATH) > LOCK_STALE_SECONDS:
            os.remove(LOCK_PATH)
    except OSError:
        pass
    try:
        fd = os.open(LOCK_PATH, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return True
    except FileExistsError:
        return False


def _locked_refresh(max_age_days):
    if not _acquire_refresh_lock():
        log.info("Another process is refreshing the World Bank cache; skipping")
        return
    try:
        refresh_all(max_age_days=max_age_days)
    finally:
        try:
            os.remove(LOCK_PATH)
        except OSError:
            pass


def start_background_refresh(max_age_days=DEFAULT_MAX_AGE_DAYS):
    """Refresh stale cache entries in a daemon thread (once per process)."""
    global _refresh_started
    if _refresh_started:
        return
    _refresh_started = True
    threading.Thread(
        target=_locked_refresh, args=(max_age_days,),
        name="wb-cache-refresh", daemon=True,
    ).start()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    parser = argparse.ArgumentParser(description="Build/refresh the World Bank data cache")
    parser.add_argument("--force", action="store_true", help="re-download everything")
    parser.add_argument("--max-age-days", type=float, default=DEFAULT_MAX_AGE_DAYS)
    args = parser.parse_args()
    refresh_all(max_age_days=args.max_age_days, force=args.force)
