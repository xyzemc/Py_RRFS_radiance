import numpy as np
import matplotlib.pyplot as plt
import netCDF4 as nc
import os
from datetime import datetime, timedelta

# Input configuration
#base_path = "/scratch1/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSV2/v2.1.0/exp/baseline001_3denvar12km210_abi_fix/com/rrfs/v2.1.0"
#base_path = "/scratch1/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSv2_atms/workflow/v2.1.0/exp/baseline001_3denvar12km210_atms/com/rrfs/v2.1.0"
base_path = "/scratch3/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSv2_atms/workflow/v2.1.1/exp/baseline001_3denvar12km210_ABI_AIRCAR/com/rrfs/v2.1.1"
start_dt = datetime.strptime("20240506 00", "%Y%m%d %H")
end_dt   = datetime.strptime("20240517 00", "%Y%m%d %H")
subpath = "jedivar/det/jdiag_aircar_specificHumidity_133.nc"
jdiagname = subpath.split('/')[-1]
instrument = jdiagname.replace('jdiag_', '').replace('.nc', '')
exp = 'abiaircar'

# Storage for time series
mean_bc = []
mean_nbc = []
std_bc = []
std_nbc = []
time_labels = []

# Loop over hourly cycles
current_dt = start_dt
while current_dt <= end_dt:
    date_str = current_dt.strftime("%Y%m%d")
    hour_str = current_dt.strftime("%H")
    file_path = os.path.join(base_path, f"rrfs.{date_str}", hour_str, subpath)
    time_label = current_dt.strftime("%m-%d %H")

    if not os.path.exists(file_path):
        print(f"Missing: {file_path}")
        current_dt += timedelta(hours=1)
        continue

    try:
        ncd = nc.Dataset(file_path, mode='r')
        ombg_bc = ncd.groups['ombg'].variables['specificHumidity'][:]  # bias-corrected OMB
        bias = ncd.groups['ObsBias0'].variables['specificHumidity'][:]  # bias
        ombg_nbc = ombg_bc + bias  # non-bias-corrected OMB
        qcflag = ncd.groups['EffectiveQC0'].variables['specificHumidity'][:]

        valid = qcflag[:] == 0
        bc_vals = ombg_bc[valid]
        nbc_vals = ombg_nbc[valid]


        mean_bc.append(np.mean(bc_vals))
        mean_nbc.append(np.mean(nbc_vals))
        std_bc.append(np.std(bc_vals))
        std_nbc.append(np.std(nbc_vals))

        time_labels.append(time_label)
        ncd.close()
        print(f"Processed: {file_path}")
    except Exception as e:
        print(f"Failed to read {file_path}: {e}")

    current_dt += timedelta(hours=1)

# Output directory
output_dir = "./ombg_stats_time_series"
os.makedirs(output_dir, exist_ok=True)

fig, axs = plt.subplots(2, 1, figsize=(8, 5), sharex=True)

# Mean OMB plot
axs[0].plot(time_labels, mean_nbc, label="Mean OMB (NBC)", color='red')
axs[0].plot(time_labels, mean_bc, label="Mean OMB (BC)", color='blue')
axs[0].axhline(0, linestyle='--', color='gray')
axs[0].set_ylabel("Mean OMB (K)")
axs[0].set_title(f"{instrument} - Mean OMB Over Time")
axs[0].grid(False)
axs[0].legend()

# Std Dev OMB plot
axs[1].plot(time_labels, std_nbc, label="Std OMB (NBC)", color='red', linestyle='--')
axs[1].plot(time_labels, std_bc, label="Std OMB (BC)", color='blue', linestyle='--')
axs[1].set_ylabel("Std Dev (K)")
axs[1].set_xlabel("Cycle Time")
axs[1].set_title(f"{instrument} - Std Dev of OMB Over Time")
axs[1].tick_params(axis='x', rotation=45)
axs[1].grid(False)
axs[1].legend()

# Set x-axis ticks every 6 cycles
step = 11
xticks = time_labels[::step]
axs[1].set_xticks(xticks)
axs[1].set_xticklabels(xticks, rotation=45)


#plt.suptitle(f"{instrument} - OMB Statistics ", fontsize=14)
#plt.tight_layout(rect=[0, 0, 1, 0.95])  # Make space for suptitle
plt.tight_layout()

start_ymd=start_dt.strftime("%Y%m%d")
end_ymd=end_dt.strftime("%Y%m%d")

save_path = os.path.join(output_dir, f"{instrument}_ombg_mean_std_{start_ymd}_{end_ymd}_{exp}.png")
plt.savefig(save_path, dpi=100)
plt.close()
print(f"Saved: {save_path}")

