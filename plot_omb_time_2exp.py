import numpy as np
import matplotlib.pyplot as plt
import netCDF4 as nc
import os
from datetime import datetime, timedelta

# Input configuration
base_paths = {
    "Monitor_ABI": "/scratch3/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSv2_atms/workflow/v2.1.1/exp/baseline001_3denvar12km210_ABI_monitor/com/rrfs/v2.1.1",
    "DA_ABI": "/scratch3/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSv2_atms/workflow/v2.1.1/exp/baseline001_3denvar12km210_ABI_AIRCAR/com/rrfs/v2.1.1",
}

start_dt = datetime.strptime("20240506 00", "%Y%m%d %H")
end_dt   = datetime.strptime("20240517 00", "%Y%m%d %H")
subpath = "jedivar/det/jdiag_abi_g18.nc"
instrument = subpath.split('/')[-1].replace('jdiag_', '').replace('.nc', '')

# Initialize stats and time tracking per experiment
stats = {
    exp: {
        'mean_bc': {},
        'mean_nbc': {},
        'time': []
    } for exp in base_paths
}

# Loop over hourly cycles
current_dt = start_dt
while current_dt <= end_dt:
    date_str = current_dt.strftime("%Y%m%d")
    hour_str = current_dt.strftime("%H")
    time_label = current_dt.strftime("%m-%d %H")

    for exp, base_path in base_paths.items():
        file_path = os.path.join(base_path, f"rrfs.{date_str}", hour_str, subpath)

        if not os.path.exists(file_path):
            print(f"[{exp}] Missing: {file_path}")
            continue

        try:
            ncd = nc.Dataset(file_path, mode='r')
            ombg_bc = ncd.groups['ombg'].variables['brightnessTemperature'][:]
            bias = ncd.groups['ObsBias0'].variables['brightnessTemperature'][:]
            ombg_nbc = ombg_bc + bias
            qcflag = ncd.groups['EffectiveQC0'].variables['brightnessTemperature'][:]
            channels = ncd.variables['Channel'][:]

            valid_data_found = False

            for i, ch in enumerate(channels):
                valid = qcflag[:, i] >= 0
                bc_vals = ombg_bc[valid, i]
                nbc_vals = ombg_nbc[valid, i]

                if bc_vals.size == 0 or nbc_vals.size == 0:
                    continue

                valid_data_found = True

                for key in ['mean_bc', 'mean_nbc']:
                    if ch not in stats[exp][key]:
                        stats[exp]['mean_bc'][ch] = []
                        stats[exp]['mean_nbc'][ch] = []

                #stats[exp]['mean_bc'][ch].append(np.mean(bc_vals))
                stats[exp]['mean_nbc'][ch].append(np.mean(nbc_vals))

            if valid_data_found:
                stats[exp]['time'].append(time_label)

            ncd.close()
            print(f"[{exp}] Processed: {file_path}")
        except Exception as e:
            print(f"[{exp}] Failed to read {file_path}: {e}")

    current_dt += timedelta(hours=1)

# Output directory
output_dir = "./ombg_stats_mean_time_series_compare"
os.makedirs(output_dir, exist_ok=True)

# Plot per channel (mean only)
all_channels = sorted(set(stats['Monitor_ABI']['mean_bc'].keys()) | set(stats['DA_ABI']['mean_bc'].keys()))

for ch in all_channels:
    fig, ax = plt.subplots(figsize=(10, 4))

    for exp, color in zip(base_paths.keys(), ['blue', 'green']):
        time_exp = stats[exp]['time']

        if ch in stats[exp]['mean_bc'] and len(stats[exp]['mean_bc'][ch]) == len(time_exp):
            ax.plot(time_exp, stats[exp]['mean_bc'][ch], label=f"{exp} Mean (BC)", color=color)
        if ch in stats[exp]['mean_nbc'] and len(stats[exp]['mean_nbc'][ch]) == len(time_exp):
            ax.plot(time_exp, stats[exp]['mean_nbc'][ch], label=f"{exp} Mean (NBC)", color=color, linestyle='--')

    ax.axhline(0, linestyle='--', color='gray')
    ax.set_ylabel("Mean OMB (K)")
    ax.set_xlabel("Cycle Time")
    ax.set_title(f"{instrument} Channel {int(ch)} - Mean OMB Over Time")
    ax.legend()
    ax.tick_params(axis='x', rotation=45)
    ax.grid(False)

    # Set x-axis ticks every ~11 points
    all_times = sorted(set(stats['Monitor_ABI']['time'] + stats['DA_ABI']['time']))
    step = 11
    xticks = all_times[::step]
    ax.set_xticks(xticks)
    ax.set_xticklabels(xticks, rotation=45)

    plt.tight_layout()

    start_ymd = start_dt.strftime("%Y%m%d")
    end_ymd = end_dt.strftime("%Y%m%d")
    save_path = os.path.join(output_dir, f"{instrument}_mean_compare_channel_{int(ch)}_{start_ymd}_{end_ymd}.png")
    plt.savefig(save_path, dpi=100)
    plt.close()
    print(f"Saved: {save_path}")

