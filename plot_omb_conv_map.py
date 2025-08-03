import numpy as np
import matplotlib.pyplot as plt
import netCDF4 as nc
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import os

# Configuration
datetime_str = "2024050601"
base_path = "/scratch3/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSv2_atms/workflow/v2.1.1/exp/baseline001_3denvar12km210_ABI_AIRCAR/com/rrfs/v2.1.1"
subpath = "jedivar/det/jdiag_aircar_airTemperature_133.nc"
jdiagname = subpath.split('/')[-1]  # get file name only
varname = jdiagname.replace("jdiag_aircar_", "").replace(".nc", "")
print(varname)


# Construct file path
date_str = datetime_str[:8]
hour_str = datetime_str[8:]
file_path = os.path.join(base_path, f"rrfs.{date_str}", hour_str, subpath)

# Open file and extract variables
if not os.path.exists(file_path):
    raise FileNotFoundError(f"File not found: {file_path}")

ncd = nc.Dataset(file_path, mode='r')

# Read variables
omb_bc = ncd.groups['ombg'].variables['airTemperature'][:]
bias = ncd.groups['ObsBias0'].variables['airTemperature'][:]
omb_nbc = omb_bc + bias
qcflag = ncd.groups['EffectiveQC0'].variables['airTemperature'][:]

lat = ncd.groups['MetaData'].variables['latitude'][:]
lon = ncd.groups['MetaData'].variables['longitude'][:]

ncd.close()

# Mask invalid data
valid = (qcflag[:] == 0) & np.isfinite(omb_nbc) & np.isfinite(lat) & np.isfinite(lon)
lat_valid = lat[valid]
lon_valid = lon[valid]
omb_valid = omb_nbc[valid]  # or omb_bc[valid] for bias-corrected

# Stats
data_count = len(omb_valid)
omb_min = np.min(omb_valid)
omb_max = np.max(omb_valid)
omb_mean = np.mean(omb_valid)

# Plotting
plt.figure(figsize=(10, 6))
ax = plt.axes(projection=ccrs.PlateCarree())
sc = ax.scatter(lon_valid, lat_valid, c=omb_valid, s=5, cmap='RdBu_r',
                vmin=-0.002, vmax=0.002, transform=ccrs.PlateCarree())
ax.coastlines()
ax.add_feature(cfeature.BORDERS, linestyle=':')
ax.add_feature(cfeature.STATES, linewidth=0.5)
ax.set_title(f"OMB (NBC) for {varname}\n{datetime_str}", fontsize=14)

# Colorbar
cbar = plt.colorbar(sc, orientation='vertical', shrink=0.75, pad=0.02)
cbar.set_label('OMB (kg/kg)')

# Add stats box
stats_text = (
    f"Valid obs: {data_count}\n"
    f"Min OMB: {omb_min:.2e}\n"
    f"Max OMB: {omb_max:.2e}\n"
    f"Mean OMB: {omb_mean:.2e}"
)
ax.text(0.01, 0.01, stats_text, transform=ax.transAxes,
        fontsize=10, verticalalignment='bottom',
        bbox=dict(boxstyle="round", facecolor="white", alpha=0.8))

plt.tight_layout()
output_dir = "./ombg_map_plot"
os.makedirs(output_dir, exist_ok=True)
save_path = os.path.join(output_dir, f"ombg_nbc_{varname}_map_{datetime_str}.png")
plt.savefig(save_path, dpi=150)
plt.close()

print(f"Saved plot to: {save_path}")

