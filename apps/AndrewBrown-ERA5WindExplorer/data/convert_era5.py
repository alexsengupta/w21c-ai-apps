#!/usr/bin/env python3

import json
import xarray as xr

INPUT_FILE = "era5_ml_wind.nc"
OUTPUT_FILE = "era5_ml_wind.json"

print(f"Loading {INPUT_FILE}...")

ds = xr.open_dataset(INPUT_FILE)

print(ds)
print("u dtype:", ds.u.dtype)
print("v dtype:", ds.v.dtype)

output = {
    "lat": ds.lat.values.tolist(),
    "lon": ds.lon.values.tolist(),
    "height": ds.height.values.tolist(),

    "time": [
        str(t)
        for t in ds.time.values
    ],

    "u": ds.u.values.tolist(),
    "v": ds.v.values.tolist()
}

print(f"Writing {OUTPUT_FILE}...")

with open(OUTPUT_FILE, "w") as f:
    json.dump(output, f)

print("Done.")
print(f"Output written to {OUTPUT_FILE}")

print("Array dimensions:")
print("time   =", len(output["time"]))
print("lat    =", len(output["lat"]))
print("lon    =", len(output["lon"]))
print("height =", len(output["height"]))
