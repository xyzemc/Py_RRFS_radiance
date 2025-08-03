import numpy as np
import matplotlib.pyplot as plt
import netCDF4 as nc
import seaborn as sns
import os
from datetime import datetime, timedelta

# Input configuration
#base_path = "/scratch1/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSV2/v2.1.0/exp/baseline001_3denvar12km210_abi_fix/com/rrfs/v2.1.0"
#base_path = "/scratch1/NCEPDEV/fv3-cam/Xiaoyan.Zhang/RRFSv2_atms/workflow/v2.1.0/exp/baseline001_3denvar12km210_atms/com/rrfs/v2.1.0"
base_path = "/scratch3/NCEPDEV/fv3-cam/Xiaoyan.Zhang/scratch1_backup/fv3-cam/RRFSV2_retro/baseline001_3denvar12km210_atms/com"
start_dt = datetime.strptime("20240507 00", "%Y%m%d %H")
end_dt   = datetime.strptime("20240507 23", "%Y%m%d %H")
#subpath = "jedivar/det/jdiag_abi_g18.nc"
subpath = "jedivar/det/jdiag_atms_n21.nc"
jdiagname = subpath.split('/')[-1]
instrument = jdiagname.replace('jdiag_', '').replace('.nc', '')

# Prepare data containers
ombg_bc_all = {}   # Bias-corrected OMB
ombg_nbc_all = {}  # Uncorrected OMB

# Loop through hourly directories
current_dt = start_dt
while current_dt <= end_dt:
    date_str = current_dt.strftime("%Y%m%d")
    hour_str = current_dt.strftime("%H")
    file_path = os.path.join(base_path, f"rrfs.{date_str}", hour_str, subpath)
    print('file_path =', file_path)

    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        current_dt += timedelta(hours=1)
        continue

    try:
        ncd = nc.Dataset(file_path, mode='r')

        ombg_bc = ncd.groups['ombg'].variables['brightnessTemperature'][:]  # Bias-corrected
        bias    = ncd.groups['ObsBias0'].variables['brightnessTemperature'][:]  # Bias
        ombg_nbc = ombg_bc + bias  # Before bias correction
        qcflag  = ncd.groups['EffectiveQC0'].variables['brightnessTemperature'][:]
        channels = ncd.variables['Channel'][:]

        # Accumulate valid data for each channel
        for i, ch in enumerate(channels):
            valid = qcflag[:, i] == 0
            bc_vals = ombg_bc[valid, i]
            nbc_vals = ombg_nbc[valid, i]
            print('-----------------ch-------------',ch)
            if ch == 1:
               print("cycle, max, min---", current_dt, nbc_vals.max(), nbc_vals.min())

            if ch not in ombg_bc_all:
                ombg_bc_all[ch] = []
                ombg_nbc_all[ch] = []

            ombg_bc_all[ch].extend(bc_vals.tolist())
            ombg_nbc_all[ch].extend(nbc_vals.tolist())

        ncd.close()
        print(f"Processed: {file_path}")
    except Exception as e:
        print(f"Failed reading {file_path}: {e}")

    current_dt += timedelta(hours=1)

# Output directory
#output_dir = "./combined_histograms"
output_dir = "./test_histograms"
os.makedirs(output_dir, exist_ok=True)

# Plotting combined histograms for each channel
for ch in sorted(ombg_bc_all.keys()):
    bc = np.array(ombg_bc_all[ch])
    nbc = np.array(ombg_nbc_all[ch])

    if bc.size == 0 or nbc.size == 0:
        print(f"Skipping channel {ch} (no valid data).")
        continue

    stats_bc = {"Mean": bc.mean(), "Std": bc.std(), "Min": bc.min(), "Max": bc.max()}
    stats_nbc = {"Mean": nbc.mean(), "Std": nbc.std(), "Min": nbc.min(), "Max": nbc.max()}

    plt.figure(figsize=(6, 4))
    #plt.hist(nbc, bins=50, alpha=0.5, color='blue', label='OMB (No Bias Correction)', density=True)
    #plt.hist(bc, bins=50, alpha=0.5, color='red', label='OMB (Bias Corrected)', density=True)
    sns.kdeplot(nbc, color='red', linewidth=2, label='No Bias Correction')
    sns.kdeplot(bc, color='blue', linewidth=2, label='Bias Corrected')
    plt.axvline(x=0, color='black', linestyle='--', linewidth=1)

    text_str = (
        f"OMB NBC: Mean={stats_nbc['Mean']:.2f}, Std={stats_nbc['Std']:.2f}, "
        f"Min={stats_nbc['Min']:.2f}, Max={stats_nbc['Max']:.2f}\n"
        f"OMB BC: Mean={stats_bc['Mean']:.2f}, Std={stats_bc['Std']:.2f}, "
        f"Min={stats_bc['Min']:.2f}, Max={stats_bc['Max']:.2f}"
    )
    plt.text(0.01, 0.98, text_str, transform=plt.gca().transAxes, fontsize=6,
             verticalalignment='top', bbox=dict(boxstyle="round", facecolor="white", alpha=0.8))

    plt.xlabel("Brightness Temperature Difference (K)")
    plt.ylabel("Density")
    plt.title(f"{instrument}  Histogram & KDE of OMB for Channel {int(ch)}")
    plt.legend(fontsize=6)
    plt.grid(True)
    save_path = os.path.join(output_dir, f"{instrument}_histogram_channel_{int(ch)}.png")
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {save_path}")

