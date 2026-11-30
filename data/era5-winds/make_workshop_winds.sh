#!/bin/bash
# make_workshop_winds.sh -- run on Gadi
module load cdo

base=/g/data/rt52/era5
mon=200909
box=90,179.75,-59.75,-5
dates=2009-09-20T00:00:00,2009-09-25T00:00:00
hours=0,3,6,9,12,15,18,21
levs=1000,925,850,700,500,400,300,200

for v in w; do
  cdo -b F32 -z zip_4 \
      -gridboxmean,4,4 \
      -sellevel,$levs \
      -selhour,$hours \
      -seldate,$dates \
      -sellonlatbox,$box \
      $base/pressure-levels/reanalysis/$v/2009/*${mon}01-*.nc  ${v}_sub.nc
done

# surface pressure (check this path with ls first)
cdo -b F32 -z zip_4 -gridboxmean,4,4 -selhour,$hours -seldate,$dates \
    -sellonlatbox,$box $base/single-levels/reanalysis/sp/2009/*${mon}01-*.nc  sp_sub.nc

cdo merge u_sub.nc v_sub.nc w_sub.nc sp_sub.nc workshop_winds_sep2009.nc
ncdump -h workshop_winds_sep2009.nc
