import numpy as np
import matplotlib.pyplot as plt
import netCDF4 as nc
import cartopy.crs as ccrs
import cartopy.feature as cfeature

def load_omb(fname, ch_index):
    ncd = nc.Dataset(fname, 'r')
    latData = ncd.groups['MetaData'].variables['latitude'][:].ravel()
    lonData = ncd.groups['MetaData'].variables['longitude'][:].ravel()
    obsVal  = ncd.groups['ObsValue'].variables['brightnessTemperature'][:]
    hofx    = ncd.groups['hofx0'].variables['brightnessTemperature'][:]
    qcflag  = ncd.groups['EffectiveQC0'].variables['brightnessTemperature'][:]
    ombg = ncd.groups['ombg'].variables['brightnessTemperature'][:]
    channelNumbers = ncd.variables['Channel'][:]
    
    valid = (qcflag[:, ch_index] == 0) & ~np.isnan(obsVal[:, ch_index]) & ~np.isnan(hofx[:, ch_index])
    lat = latData[valid]
    lon = lonData[valid]
    #omb = obsVal[valid, ch_index]# - hofx[valid, ch_index]
    omb = ombg[valid, ch_index]
    stats = {
        "count": len(omb),
        "mean": np.mean(omb),
        "std": np.std(omb),
        "min": np.min(omb),
        "max": np.max(omb)
    }
    return lat, lon, omb, stats, channelNumbers[ch_index]

# Input files and settings
file_g16 = "/scratch1/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSV2/v2.1.0/exp/baseline001_3denvar12km210_abi_fix/com/rrfs/v2.1.0/rrfs.20240506/03/jedivar/det/jdiag_abi_g16.nc"
file_g18 = "/scratch1/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSV2/v2.1.0/exp/baseline001_3denvar12km210_abi_fix/com/rrfs/v2.1.0/rrfs.20240506/03/jedivar/det/jdiag_abi_g18.nc"
channel_index = 3  # e.g., ABI channel 8

# Load both
lat16, lon16, omb16, stats16, ch = load_omb(file_g16, channel_index)
lat18, lon18, omb18, stats18, _ = load_omb(file_g18, channel_index)

# Unified color scale
vmin = min(np.min(omb16), np.min(omb18), -5)
vmax = max(np.max(omb16), np.max(omb18), 5)

# --- Plot on single map ---
fig = plt.figure(figsize=(12, 6))
ax = plt.axes(projection=ccrs.PlateCarree())
ax.set_extent([-130, -60, 20, 55])

# Map features
ax.add_feature(cfeature.LAND, facecolor='wheat')
ax.add_feature(cfeature.OCEAN, facecolor='lightblue')
ax.add_feature(cfeature.COASTLINE)
ax.add_feature(cfeature.BORDERS, linestyle=':')
ax.add_feature(cfeature.STATES, linewidth=0.5)
ax.gridlines(draw_labels=True, linewidth=0.3, color='gray', linestyle='--')

# Scatter ABI-G16
sc1 = ax.scatter(lon16, lat16, c=omb16, s=9, cmap='Purples', vmin=vmin, vmax=vmax, label='ABI-G16', transform=ccrs.PlateCarree(), alpha=0.7, edgecolors='none')

# Scatter ABI-G18 with white edge to distinguish
sc2 = ax.scatter(lon18, lat18, c=omb18, s=9, cmap='Reds', vmin=vmin, vmax=vmax, label='ABI-G18', transform=ccrs.PlateCarree(), alpha=0.7, edgecolors='black', linewidth=0.2)

# Colorbar
cbar = plt.colorbar(sc2, ax=ax, orientation='horizontal', pad=0.06)
cbar.set_label("OMB (Obs - H(x)) [K]")

# Title and legend
ax.set_title(f"ABI-G16 & ABI-G18 OMB (Channel {int(ch)}) – {len(omb16) + len(omb18)} obs total", fontsize=13)
ax.legend(loc='lower left')

# Save and show
plt.savefig(f"ABI_G16_G18_OMB_Channel{int(ch)}_overlay_map.jpg", dpi=150)
plt.show()

