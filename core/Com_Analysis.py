import numpy as np
from filters import moving_average, remove_outliers


def analyze_measurement(
    values_A,
    values_B,
    values_C,
    calibration_coeffs,
    plate_forces,
    loadcell_coords,
    plate_center=(0.2125, 0.1625)
):
    """
    Perform center-of-mass analysis from raw loadcell signals.

    Parameters
    ----------
    values_A, values_B, values_C : list or np.ndarray
        Raw signal values from loadcells A, B, C
    calibration_coeffs : dict
        {"A": (a, b), "B": (a, b), "C": (a, b)}
    plate_forces : dict
        {"A": force_g, "B": force_g, "C": force_g}
    loadcell_coords : list of (x, y)
        Loadcell positions in meters
    plate_center : tuple
        Plate center coordinates (x, y)

    Returns
    -------
    dict
        Analysis results
    """

    # -----------------------------
    # Outlier removal
    # -----------------------------
    values_A = remove_outliers(values_A)
    values_B = remove_outliers(values_B)
    values_C = remove_outliers(values_C)

    # -----------------------------
    # Smoothing
    # -----------------------------
    smoothed_A = moving_average(values_A)
    smoothed_B = moving_average(values_B)
    smoothed_C = moving_average(values_C)

    # -----------------------------
    # Linear fit of smoothed signals
    # -----------------------------
    x = np.arange(len(smoothed_A))

    coeffs_A = np.polyfit(range(len(smoothed_A)), smoothed_A, 1)
    coeffs_B = np.polyfit(range(len(smoothed_B)), smoothed_B, 1)
    coeffs_C = np.polyfit(range(len(smoothed_C)), smoothed_C, 1)

    # -----------------------------
    # Representative value (midpoint)
    # -----------------------------
    centre_idx = int(np.round(len(x) / 2))

    rep_A = coeffs_A[0] * centre_idx + coeffs_A[1]
    rep_B = coeffs_B[0] * centre_idx + coeffs_B[1]
    rep_C = coeffs_C[0] * centre_idx + coeffs_C[1]

    representative_signals = {
        "A": rep_A,
        "B": rep_B,
        "C": rep_C,
    }

    # -----------------------------
    # Convert signals to forces
    # -----------------------------
    forces = {}
    for label, rep_val in representative_signals.items():
        a, b = calibration_coeffs[label]
        plate_force = plate_forces.get(label, 0.0)
        force = (rep_val - b) / a - plate_force
        forces[label] = force

    total_force = sum(forces.values())

    # -----------------------------
    # Compute CoM
    # -----------------------------
    X_com = sum(
        forces[label] * loadcell_coords[idx][0]
        for idx, label in enumerate(["A", "B", "C"])
    ) / total_force

    Y_com = sum(
        forces[label] * loadcell_coords[idx][1]
        for idx, label in enumerate(["A", "B", "C"])
    ) / total_force

    X_com_c = X_com - plate_center[0]
    Y_com_c = Y_com - plate_center[1]

    # -----------------------------
    # Return structured results
    # -----------------------------
    return {
        "raw": {
            "A": list(values_A),
            "B": list(values_B),
            "C": list(values_C),
        },
        "smoothed": {
            "A": list(smoothed_A),
            "B": list(smoothed_B),
            "C": list(smoothed_C),
        },
        "fit_coeffs": {
            "A": coeffs_A.tolist(),
            "B": coeffs_B.tolist(),
            "C": coeffs_C.tolist(),
        },
        "representative_signal": representative_signals,
        "forces": forces,
        "total_force": total_force,
        "com": {
            "absolute": {"x": X_com, "y": Y_com},
            "centered": {"x": X_com_c, "y": Y_com_c},
        },
        "centre_index": centre_idx,
    }
