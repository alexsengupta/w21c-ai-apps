#!/usr/bin/env python
"""Extract hourly ERA5 2 m temperature and precipitation at a few Australian sites,
1991-2020, and make daily summaries in local standard time.

Outputs (in the directory you run from):
  era5_sites_hourly.nc        all hours, all sites (netCDF)
  era5_sites_daily.csv        one row per site per day: tmean, tmax, tmin (degC), precip (mm)
  era5_sites_hourly_2016-2020.csv   last 5 years of hourly data, small enough for a browser
"""
import glob, os, sys
import numpy as np, pandas as pd, xarray as xr

BASE = os.environ.get("ERA5_BASE", "/g/data/rt52/era5/single-levels/reanalysis")
YEARS = range(int(os.environ.get("Y0", 1991)), int(os.environ.get("Y1", 2020)) + 1)

# name: (lat, lon, hours ahead of UTC). Points nudged inland so the nearest
# 0.25 degree grid cell is land, not sea. Check the "grid point used" printout.
SITES = {
    "Darwin":       (-12.50, 131.00, 9.5),
    "AliceSprings": (-23.75, 133.75, 9.5),
    "Perth":        (-32.00, 116.00, 8.0),
    "Sydney":       (-33.75, 150.75, 10.0),
    "Hobart":       (-42.75, 147.25, 10.0),
}

def find(*candidates):
    """Return (folder, variable) for the first ERA5 folder that exists."""
    for folder, var in candidates:
        if os.path.isdir(f"{BASE}/{folder}"):
            return folder, var
    sys.exit(f"None of {candidates} found under {BASE}")

def extract(folder, var):
    parts, ilat, ilon = [], None, None
    for y in YEARS:
        files = sorted(glob.glob(f"{BASE}/{folder}/{y}/*.nc"))
        if not files:
            sys.exit(f"No files for {folder} {y}")
        for f in files:
            with xr.open_dataset(f) as ds:
                if ilat is None:   # work out the nearest grid points once
                    ilat = [int(np.abs(ds.latitude.values - la).argmin()) for la, lo, _ in SITES.values()]
                    ilon = [int(np.abs(ds.longitude.values - lo % 360).argmin()) for la, lo, _ in SITES.values()]
                    for name, i, j in zip(SITES, ilat, ilon):
                        print(f"  {name:13s} grid point used: {float(ds.latitude[i]):.2f}, {float(ds.longitude[j]):.2f}")
                pts = ds[var].isel(latitude=xr.DataArray(ilat, dims="site"),
                                   longitude=xr.DataArray(ilon, dims="site")).load()
            parts.append(pts.drop_vars(["latitude", "longitude"]))
        print(f"{folder} {y} done", flush=True)
    return xr.concat(parts, "time").assign_coords(site=list(SITES))

print("Temperature:")
tfold, tvar = find(("2t", "t2m"))
t2m = extract(tfold, tvar) - 273.15                       # K -> degC

print("Precipitation:")
pfold, pvar = find(("tp", "tp"), ("mtpr", "mtpr"))
pr = extract(pfold, pvar)
pr = pr * 1000.0 if pvar == "tp" else pr * 3600.0       # m per hour, or kg m-2 s-1 -> mm per hour
pr = pr.clip(min=0)                                      # remove tiny negative packing errors
# ERA5 hourly precipitation is the total over the hour ENDING at the time stamp,
# so label each value by the start of its hour before making daily totals.
pr = pr.assign_coords(time=pr.time - np.timedelta64(1, "h"))

hourly = xr.Dataset({"t2m": t2m, "precip": pr})
hourly.t2m.attrs = {"units": "degC", "long_name": "2 m air temperature"}
hourly.precip.attrs = {"units": "mm per hour", "long_name": "precipitation in the hour starting at time"}
hourly.attrs = {"source": f"ERA5 via NCI rt52 ({tfold}, {pfold})", "note": "times are UTC"}
hourly.to_netcdf("era5_sites_hourly.nc")

rows = []
for name, (_, _, utc_off) in SITES.items():
    df = hourly.sel(site=name).to_dataframe()[["t2m", "precip"]]
    df.index = df.index + pd.Timedelta(hours=utc_off)     # UTC -> local standard time
    d = df.resample("D").agg({"t2m": ["mean", "max", "min", "count"], "precip": ["sum", "count"]})
    d.columns = ["tmean", "tmax", "tmin", "nt", "precip", "np"]
    d = d[(d.nt == 24) & (d.np == 24)].drop(columns=["nt", "np"])   # drop part-days at the ends
    d.insert(0, "site", name)
    rows.append(d.round(2))
daily = pd.concat(rows).rename_axis("date").reset_index()
daily.to_csv("era5_sites_daily.csv", index=False)

recent = hourly.sel(time=slice("2016-01-01", None)).to_dataframe()[["t2m", "precip"]].round(3)
recent.reset_index().rename(columns={"time": "time_utc"}).to_csv("era5_sites_hourly_2016-2020.csv", index=False)
print("Done:", len(daily), "daily rows")
