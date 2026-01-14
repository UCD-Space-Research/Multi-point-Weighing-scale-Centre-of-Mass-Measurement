from data_acquisition import DataAcquisition
import numpy as np
import matplotlib.pyplot as plt

def collect_samples(daq, samples=120):
    daq.flush() # <-- flush buffer before starting new measurement
    values_A, values_B, values_C = [], [], []

    count = 0
    while count < samples:
        data_line = daq.read_data()
        if data_line:
            try:
                values = data_line.rstrip(',').split(',')
                if len(values) == 3:
                    values = list(map(float, values))
                    values_A.append(values[0])
                    values_B.append(values[1])
                    values_C.append(values[2])
                    count += 1
                else:
                    print(f"[WARNING] Expected 3 values, got {len(values)}: {values}")
            except ValueError:
                print(f"[WARNING] Could not convert data: {data_line}")
    return np.mean(values_A), np.mean(values_B), np.mean(values_C)

def loadcell_calibration(port="COM4", baudrate=9600, samples=120, known_weight=493.0, output_file="calibration_factors.txt"):
    daq = DataAcquisition(port, baudrate)
    daq.connect()

    print("[INFO] Discarding first line (likely header)...")
    _ = daq.read_data()  # discard header

    print("[INFO] Collecting zero offset values...")
    zero_A, zero_B, zero_C = collect_samples(daq, samples)
    print(f"  Zero Offset A: {zero_A:.3f}")
    print(f"  Zero Offset B: {zero_B:.3f}")
    print(f"  Zero Offset C: {zero_C:.3f}")

    calibration_data = {
        "A": [zero_A],
        "B": [zero_B],
        "C": [zero_C]
    }

    # Single weight measurement
    input(f"\n[USER] Place {known_weight}g on Load Cell A and press Enter...")
    val_A, _, _ = collect_samples(daq, samples)
    calibration_data["A"].append(val_A)

    input(f"\n[USER] Place {known_weight}g on Load Cell B and press Enter...")
    _, val_B, _ = collect_samples(daq, samples)
    calibration_data["B"].append(val_B)

    input(f"\n[USER] Place {known_weight}g on Load Cell C and press Enter...")
    _, _, val_C = collect_samples(daq, samples)
    calibration_data["C"].append(val_C)

    # Double weight measurement
    input(f"\n[USER] Place {2 * known_weight}g on Load Cell A and press Enter...")
    val_A2, _, _ = collect_samples(daq, samples)
    calibration_data["A"].append(val_A2)

    input(f"\n[USER] Place {2 * known_weight}g on Load Cell B and press Enter...")
    _, val_B2, _ = collect_samples(daq, samples)
    calibration_data["B"].append(val_B2)

    input(f"\n[USER] Place {2 * known_weight}g on Load Cell C and press Enter...")
    _, _, val_C2 = collect_samples(daq, samples)
    calibration_data["C"].append(val_C2)

    daq.disconnect()

    # Now fit linear polynomials for each load cell: force = a * signal + b
    coeffs = {}
    for label in ["A", "B", "C"]:
        signals = calibration_data[label]
        forces = [0, known_weight, 2 * known_weight]
        poly_coeff = np.polyfit(forces, signals, 1)  # linear fit
        coeffs[label] = poly_coeff
        print(f"[INFO] Loadcell {label} calibration coefficients: {poly_coeff}")

    # Save coefficients to file
    with open(output_file, 'w') as f:
        for label in ["A", "B", "C"]:
            a, b = coeffs[label]
            f.write(f"Loadcell {label}: a = {a:.6f}, b = {b:.3f}\n")

    # Plot calibration results for visual verification
    for label in ["A", "B", "C"]:
        signals = calibration_data[label]
        forces = [0, known_weight, 2 * known_weight]
        a, b = coeffs[label]

    # Generate fit line
        fit_signals = np.linspace(min(forces), max(forces), 100)
        fit_weights = a * fit_signals + b

        plt.figure()
        plt.title(f"Loadcell {label} Calibration")
        plt.plot(forces, signals, 'bo', label='Measured Points')
        plt.plot(fit_signals, fit_weights, 'r-', label=f'Fit: y = {a:.4f}x + {b:.3f}')
        plt.xlabel('weight (g)')
        plt.ylabel('signal ()')
        plt.legend()
        plt.grid(True)
        plt.tight_layout()

    plt.show()




    print(f"[INFO] Calibration factors saved to {output_file}")

if __name__ == "__main__":
    loadcell_calibration()
