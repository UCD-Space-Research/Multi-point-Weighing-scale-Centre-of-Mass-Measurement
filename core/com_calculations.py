from core.data_acquisition import DataAcquisition
from core.loadcell_positions import get_loadcell_positions
import numpy as np
from core.filters import moving_average, remove_outliers

def compute_center_of_mass(port, baudrate, samples, calib_file, config_key, callback=None):
    # Load calibration factors and plate forces
    coeffs = {}
    plate_forces = {}
    
    with open(calib_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('#') or not line:
                continue

            if 'a =' in line and 'b =' in line:
                parts = line.split(':')
                if len(parts) == 2:
                    label = parts[0].split()[-1]  # e.g. 'A'
                    a_val, b_val = map(float, [v.split('=')[1].strip() for v in parts[1].split(',')])
                    coeffs[label] = (a_val, b_val)

            elif 'plate force' in line:
                parts = line.split(':')
                if len(parts) == 2:
                    label = parts[0].split()[-3]  # e.g. 'A'
                    value = float(parts[1].strip())
                    plate_forces[label] = value

    # Load positions
    coords, _ = get_loadcell_positions(config_key)

    # Collect data
    daq = DataAcquisition(port, baudrate)
    daq.connect()
    print("[INFO] Discarding first line (likely header)...")
    _ = daq.read_data()  # discard header

    print("[INFO] Collecting measurement samples...")
    _, _, _, values_A,values_B,values_C = daq.collect_samples(samples, callback=callback)
    daq.disconnect()

    #remove outliers
    values_A = remove_outliers(values_A)
    values_B = remove_outliers(values_B)
    values_C = remove_outliers(values_C)

    #smooth data
    smoothed_A = moving_average(values_A)
    smoothed_B = moving_average(values_B)
    smoothed_C = moving_average(values_C)

    # Fit line or process further if needed
    coeffs_A = np.polyfit(range(len(smoothed_A)), smoothed_A, 1)
    coeffs_B = np.polyfit(range(len(smoothed_B)), smoothed_B, 1)
    coeffs_C = np.polyfit(range(len(smoothed_C)), smoothed_C, 1)

    centre_idx = int(np.round(len(smoothed_A) / 2))

    # Calculate predicted value at 'centre' using the fit: y = a*x + b
    val_A = coeffs_A[0] * centre_idx + coeffs_A[1]
    val_B = coeffs_B[0] * centre_idx + coeffs_B[1]
    val_C = coeffs_C[0] * centre_idx + coeffs_C[1]



    # Convert signals to net forces (remove plate force)
    forces = {}
    for idx, label in enumerate(["A", "B", "C"]):
        a, b = coeffs[label]
        plate_force = plate_forces.get(label, 0)
        raw_signal = [val_A, val_B, val_C][idx]
        force = (raw_signal - b) / a - plate_force
        forces[label] = force

    total_force = sum(forces.values())

    # Calculate CoM X and Y
    X_com = sum(forces[label] * coords[idx][0] for idx, label in enumerate(["A", "B", "C"])) / total_force
    Y_com = sum(forces[label] * coords[idx][1] for idx, label in enumerate(["A", "B", "C"])) / total_force

    # Adjust to display CoM relative to centre of the plate
    x_centre = 0.2125
    y_centre = 0.1625

    X_com_c = X_com - x_centre
    Y_com_c = Y_com - y_centre

    return X_com_c, Y_com_c, total_force, X_com, Y_com, coords, values_A, values_B, values_C, smoothed_A, smoothed_B, smoothed_C, coeffs_A, coeffs_B, coeffs_C