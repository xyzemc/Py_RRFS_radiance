import numpy as np
import matplotlib.pyplot as plt
import netCDF4 as nc
import os
import argparse
from datetime import datetime, timedelta

print ("----usage: python plot_total_bias_time_sfc.py --surface type") 
# Input configuration
#base_path = "/scratch1/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSV2/v2.1.0/exp/baseline001_3denvar12km210_abi_fix/com/rrfs/v2.1.0"
#base_path = "/scratch1/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSv2_atms/workflow/v2.1.0/exp/baseline001_3denvar12km210_atms/com/rrfs/v2.1.0"
base_path = "/scratch3/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSv2_atms/workflow/v2.1.1/exp/baseline001_3denvar12km210_ABI_AIRCAR/com/rrfs/v2.1.1"
#start_dt = datetime.strptime("20240504 00", "%Y%m%d %H")
#end_dt   = datetime.strptime("20240508 00", "%Y%m%d %H")
start_dt = datetime.strptime("20240506 00", "%Y%m%d %H")
end_dt   = datetime.strptime("20240517 00", "%Y%m%d %H")
subpath = "jedivar/det/jdiag_abi_g16.nc"
#subpath = "jedivar/det/jdiag_atms_n20.nc"
jdiagname = subpath.split('/')[-1]        # "jdiag_abi_g16.nc"
instrument = jdiagname.replace('jdiag_', '').replace('.nc', '')

#---------------------------------------------

# Mapping of surface type names to index values
surface_types = {
    "water": 0,
    "land": 1,
    "ice": 2,
    "snow": 3,
    "mixed": 4
}

# Reverse mapping for printing (optional)
index_to_surface = {v: k for k, v in surface_types.items()}

# Argument parser
parser = argparse.ArgumentParser(description="Plot data for a specific surface type")
parser.add_argument(
    "--surface",
    type=str,
    required=True,
    choices=surface_types.keys(),
    help="Surface type to plot: land, ocean, ice, snow, mixed"
)
args = parser.parse_args()

# Get corresponding surface type index
surface_type = args.surface.lower()
surface_index = surface_types[surface_type]

print(f"Selected surface type: {surface_type} (index = {surface_index})")

# Example usage in your data filtering
# For example: mask = (surface_flag == surface_index)
# plot_data[mask]

#---------------------------------------------

# Storage for time series
avg_bias_timeseries = {}
std_bias_timeseries = {}
data_count_timeseries = {}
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
        bias = ncd.groups['ObsBias0'].variables['brightnessTemperature'][:]
        qcflag = ncd.groups['EffectiveQC0'].variables['brightnessTemperature'][:]
        sfc_flag = ncd.groups['DerivedMetaData'].variables['surfaceFlag'][:]
        channels = ncd.variables['Channel'][:]

        for i, ch in enumerate(channels):
            #valid = qcflag[:, i] == 0
            #valid = qcflag[:, i] >= 0
            valid = ( (qcflag[:, i] == 0) & (sfc_flag[:] == surface_index) )

            valid_bias = bias[valid, i]

            if valid_bias.size == 0:
                continue

            if ch not in avg_bias_timeseries:
                avg_bias_timeseries[ch] = []
                std_bias_timeseries[ch] = []
                data_count_timeseries[ch] = []

            avg_bias_timeseries[ch].append(np.mean(valid_bias))
            std_bias_timeseries[ch].append(np.std(valid_bias))
            data_count_timeseries[ch].append(valid_bias.size)

        time_labels.append(time_label)
        ncd.close()
        print(f"Processed: {file_path}")
    except Exception as e:
        print(f"Failed to read {file_path}: {e}")

    current_dt += timedelta(hours=1)

# Output directory
output_dir = "./bias_time_series"
os.makedirs(output_dir, exist_ok=True)
print ('avg  =', avg_bias_timeseries.keys())

# Plot per channel: Data Count, Avg Bias, Std Bias
for ch in sorted(avg_bias_timeseries.keys()):
    print ('ch ', ch)
    avg_vals = avg_bias_timeseries[ch]
    std_vals = std_bias_timeseries[ch]
    count_vals = data_count_timeseries[ch]

    fig, axs = plt.subplots(3, 1, figsize=(10, 7), sharex=True)

    # 1. Data Count (top)
    axs[0].plot(time_labels, count_vals, color='green', label="Data Count")
    axs[0].set_ylabel("Count")
    axs[0].set_title(f"{instrument} Channel {int(ch)} - QC-Passed over {surface_type} Data Count")
    axs[0].grid(False)
    axs[0].legend()

    # 2. Average Bias (middle)
    axs[1].plot(time_labels, avg_vals, color='darkred', label="Average Bias")
    axs[1].axhline(0, linestyle='--', color='gray')
    axs[1].set_ylabel("Avg Bias (K)")
    axs[1].set_title("Average Bias Over Time")
    axs[1].grid(False)
    axs[1].legend()

    # 3. Std Dev (bottom)
    axs[2].plot(time_labels, std_vals, color='darkblue', label="Std Dev of Bias")
    axs[2].set_ylabel("Std Dev (K)")
    axs[2].set_xlabel("Cycle Time")
    axs[2].set_title("Standard Deviation of Bias Over Time")
    axs[2].tick_params(axis='x', rotation=45)
    axs[2].grid(False)
    axs[2].legend()

    # Set x-axis ticks every 6 cycles
    step = 11
    xticks = time_labels[::step]
    axs[2].set_xticks(xticks)
    axs[2].set_xticklabels(xticks, rotation=45)

    start_ymd=start_dt.strftime("%Y%m%d")
    end_ymd=end_dt.strftime("%Y%m%d")
    #save_path = os.path.join(output_dir, f"{instrument}_bias_timeseries_channel_{int(ch)}_{start_ymd}_{end_ymd}.png")
    save_path = os.path.join(output_dir, f"{instrument}_bias_timeseries_channel_{int(ch)}_{start_ymd}_{end_ymd}_{surface_type}.png")

    plt.tight_layout()
    plt.savefig(save_path, dpi=100)
    plt.close()
    print(f"Saved: {save_path}")

