import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np
import os
import netCDF4 as nc
from datetime import datetime, timedelta

# --- Function to load lat, lon, brightness temp (QC=0) ---
def load_bt_from_jdiag_atms(fname):
    try:
        ncd = nc.Dataset(fname, 'r')
        lat = ncd.groups['MetaData'].variables['latitude'][:].ravel()
        lon = ncd.groups['MetaData'].variables['longitude'][:].ravel()
        qcflag = ncd.groups['EffectiveQC0'].variables['brightnessTemperature'][:]
        bt = ncd.groups['ObsValue'].variables['brightnessTemperature'][:]
        ombg = ncd.groups['ombg'].variables['brightnessTemperature'][:]
        bias = ncd.groups['ObsBias0'].variables['brightnessTemperature'][:]
        ombg_nbc = ombg+bias
        bt = ombg_nbc
        valid = qcflag[:, 0] == 0  # Channel 1, QC=0
        return lat[valid], lon[valid], bt[valid, 0]
    except Exception as e:
        print(f"Failed to read {fname}: {e}")
        return np.array([]), np.array([]), np.array([])

# --- CONUS domain ---
lon_min, lon_max = -130, -60
lat_min, lat_max = 20, 55

# --- Experiment path ---
#exp_path = "/scratch1/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSv2_atms/workflow/v2.1.0/exp/baseline001_3denvar12km210_atms/com/rrfs/v2.1.0"
exp_path = "/scratch3/NCEPDEV/fv3-cam/Xiaoyan.Zhang/scratch1_backup/fv3-cam/RRFSV2_retro/baseline001_3denvar12km210_atms/com"
instrument = "atms_npp"
date_base = datetime.strptime("2024050700", "%Y%m%d%H")

# --- Time bins: label, start hour, end hour ---
time_bins = [
    ("01Z–06Z", 1, 7),
    ("07Z–12Z", 7, 13),
    ("13Z–18Z", 13, 19),
    ("19Z–00Z", 19, 24),
]
binned_files = {label: [] for (label, _, _) in time_bins}

# --- Gather files by time bin ---
for h in range(24):
    cyc_time = date_base + timedelta(hours=h)
    date_str = cyc_time.strftime("%Y%m%d")
    hour_str = cyc_time.strftime("%H")
    fname = os.path.join(
        exp_path,
        f"rrfs.{date_str}",
        hour_str,
        "jedivar",
        "det",
        f"jdiag_{instrument}.nc"
    )
    if os.path.exists(fname):
        hour_int = int(hour_str)
        for (label, start_hour, end_hour) in time_bins:
            if start_hour <= hour_int < end_hour:
                binned_files[label].append(fname)
                break

# --- Create 2x2 subplot grid ---
fig, axs = plt.subplots(nrows=2, ncols=2, figsize=(12, 10),
                        subplot_kw={'projection': ccrs.PlateCarree()})
axs = axs.flatten()

all_bt_concat = []  # collect all BTs for consistent color scale
sc_list = []

for i, (label, _, _) in enumerate(time_bins):
    ax = axs[i]
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())
    ax.add_feature(cfeature.BORDERS, linewidth=0.5)
    ax.add_feature(cfeature.STATES, linewidth=0.5)
    ax.coastlines(resolution='10m', linewidth=0.5)

    all_lat, all_lon, all_bt = [], [], []
    for file in binned_files[label]:
        lat, lon, bt = load_bt_from_jdiag_atms(file)
        if len(lat) > 0:
            all_lat.append(lat)
            all_lon.append(lon)
            all_bt.append(bt)

    if all_lat:
        lat_plot = np.concatenate(all_lat)
        lon_plot = np.concatenate(all_lon)
        bt_plot = np.concatenate(all_bt)
        all_bt_concat.append(bt_plot)

        sc = ax.scatter(lon_plot, lat_plot, c=bt_plot, cmap='jet', s=1, transform=ccrs.PlateCarree())
        sc_list.append(sc)
        #ax.set_title(f"{instrument} Ch 1 BT {label} — Count: {len(bt_plot):,}")
    else:
        ax.set_title(f"{instrument} Ch 1 BT {label} — No Data")

# --- Colorbar scaling & display ---
if all_bt_concat:
    bt_all = np.concatenate(all_bt_concat)
    vmin = np.nanpercentile(bt_all, 2)
    #vmin = np.nanpercentile(bt_all, 0)
    print('xxxxxx vmin = ', bt_all.min())
    vmax = np.nanpercentile(bt_all, 98)
    for sc in sc_list:
        sc.set_clim(vmin=vmin, vmax=vmax)

    cbar = fig.colorbar(sc_list[0], ax=axs, orientation='horizontal',
                    shrink=0.8, pad=0.1)  # pad adjusts vertical spacing
    cbar.set_label("Brightness Temperature (K)")


#plt.suptitle(f"{instrument} Channel 1 Brightness Temperature over CONUS (QC=0)", fontsize=16)
plt.suptitle(f"{instrument} Channel 1 O-B over CONUS (QC=0)", fontsize=16)
plt.subplots_adjust(left=0.05, right=0.95, top=0.92, bottom=0.25, hspace=0.15, wspace=0.15)
plt.show()

