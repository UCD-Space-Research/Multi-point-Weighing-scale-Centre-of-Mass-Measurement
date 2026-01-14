from core.data_acquisition import DataAcquisition
from PyQt6.QtWidgets import QMessageBox
import matplotlib.pyplot as plt
from core.filters import moving_average, remove_outliers 
import numpy as np

#for windows use com4
#for mac use /dev/tty.usbserial-1130

import time

def measure_sampling_frequency(daq, num_samples=100):
    start_time = time.time()
    count = 0
    while count < num_samples:
        data_line = daq.read_data()
        if data_line:
            count += 1
    end_time = time.time()
    elapsed = end_time - start_time
    fs = num_samples / elapsed
    return fs

def zero_offset_calibration(port="/dev/tty.usbserial-130", baudrate=9600, samples=120, output_file="cal_vals.txt", callback=None):
    daq = DataAcquisition(port, baudrate)
    daq.connect()

    offsets_A = []
    offsets_B = []
    offsets_C = []

    print(f"[INFO] Discarding first line (likely header)...")
    _ = daq.read_data()  # Discard first line

    sampling_frequency = measure_sampling_frequency(daq)
    print(f"[INFO] Collecting {samples} samples for zero offset calibration...")

    try:
        count = 0
        while count < samples:
            data_line = daq.read_data()
            if data_line:
                try:
                    # Remove trailing comma(s) and split
                    values = data_line.rstrip(',').split(',')

                    if len(values) == 3:
                        values = list(map(float, values))
                        offsets_A.append(values[0])
                        offsets_B.append(values[1])
                        offsets_C.append(values[2])
                        count += 1
                    else:
                        print(f"[WARNING] Expected 3 values, got {len(values)}: {values}")

                except ValueError as ve:
                    print(f"[WARNING] Could not convert data: {data_line}")
    except KeyboardInterrupt:
        print("\n[INFO] Calibration interrupted by user.")
    finally:
        daq.disconnect()

    if offsets_A and offsets_B and offsets_C:
        # Compute averages
        zero_offset_A = np.mean(offsets_A)
        zero_offset_B = np.mean(offsets_B)
        zero_offset_C = np.mean(offsets_C)

        print("[INFO] Zero offsets calculated:")
        print(f"  Loadcell A: {zero_offset_A:.3f}")
        print(f"  Loadcell B: {zero_offset_B:.3f}")
        print(f"  Loadcell C: {zero_offset_C:.3f}")

        # Save to file
        with open(output_file, 'w') as f:
            f.write(f"Zero offset A: {zero_offset_A:.3f}\n")
            f.write(f"Zero offset B: {zero_offset_B:.3f}\n")
            f.write(f"Zero offset C: {zero_offset_C:.3f}\n")
        print(f"[INFO] Zero offsets  and sampling frequency saved to {output_file}")
        with open("calibration_factors.txt", 'a') as f:
            f.write(f"\n# Sampling parameters\n")
            f.write(f"Sampling Frequency: {sampling_frequency:.2f} Hz\n")

        print(f"[INFO] Sampling frequency saved to calibration_factors.txt")
        

    else:
        print("[ERROR] No valid data collected. Zero offsets not calculated.")


def loadcell_calibration(port="/dev/tty.usbserial-130", baudrate=9600, samples=120, known_weight=493.0, output_file="calibration_factors.txt", callback=None):
    daq = DataAcquisition(port, baudrate)
    daq.connect()

    print("[INFO] Discarding first line (likely header)...")
    _ = daq.read_data()  # discard header

    print("[INFO] Collecting zero offset values...")
    zero_A, zero_B, zero_C, _, _,_ = daq.collect_samples(samples, callback=callback)
    print(f"  Zero Offset A: {zero_A:.3f}")
    print(f"  Zero Offset B: {zero_B:.3f}")
    print(f"  Zero Offset C: {zero_C:.3f}")

    calibration_data = {
        "A": [zero_A],
        "B": [zero_B],
        "C": [zero_C]
    }

    # Single weight measurement
    QMessageBox.information(None, "Loadcell Calibration", f"Place {known_weight}g on Load Cell A and click OK to continue.") 
    val_A, _, _ ,_,_,_= daq.collect_samples(samples, callback=callback)
    calibration_data["A"].append(val_A)
    
    QMessageBox.information(None, "Loadcell Calibration", f"Place {known_weight}g on Load Cell B and click OK to continue.") 
    _, val_B, _ ,_,_,_= daq.collect_samples(samples, callback=callback)
    calibration_data["B"].append(val_B)
    
    QMessageBox.information(None, "Loadcell Calibration", f"Place {known_weight}g on Load Cell C and click OK to continue.") 
    _, _, val_C,_,_,_ = daq.collect_samples(samples, callback=callback)
    calibration_data["C"].append(val_C)

    # Double weight measurement
    QMessageBox.information(None, "Loadcell Calibration", f"Place 2x {known_weight}g on Load Cell A and click OK to continue.") 
    val_A2, _, _ ,_,_,_= daq.collect_samples(samples, callback=callback)
    calibration_data["A"].append(val_A2)

    QMessageBox.information(None, "Loadcell Calibration", f"Place 2x {known_weight}g on Load Cell B and click OK to continue.")
    _, val_B2, _ ,_,_,_= daq.collect_samples(samples, callback=callback)
    calibration_data["B"].append(val_B2)

    QMessageBox.information(None, "Loadcell Calibration", f"Place 2x {known_weight}g on Load Cell C and click OK to continue.")
    _, _, val_C2,_,_,_ = daq.collect_samples(samples, callback=callback)
    calibration_data["C"].append(val_C2)

    daq.disconnect()

    # Now fit linear polynomials for each load cell: signal = a * force + b
    coeffs = {}
    for label in ["A", "B", "C"]:
        signals = calibration_data[label]
        forces = [0, known_weight, 2 * known_weight]
        poly_coeff = np.polyfit(forces, signals, 1)  # linear fit
        coeffs[label] = poly_coeff.tolist()
        print(f"[INFO] Loadcell {label} calibration coefficients: {poly_coeff}")

    # Save coefficients to file
    with open(output_file, 'w') as f:
        for label in ["A", "B", "C"]:
            a, b = coeffs[label]
            f.write(f"Loadcell {label}: a = {a:.6f}, b = {b:.3f}\n")

    print(f"[INFO] Calibration factors saved to {output_file}")
    return coeffs, calibration_data

def plate_calibration(port="/dev/tty.usbserial-130", baudrate=9600, samples=120, known_weight=493.0, output_file="calibration_factors.txt", callback=None):
    daq = DataAcquisition(port, baudrate)
    daq.connect()
    
    print(f"[INFO] Discarding first line (likely header)...")
    _ = daq.read_data()  # Discard first line

    mean_A, mean_B, mean_C, values_A, values_B, values_C = daq.collect_samples(samples, callback=callback)
    daq.disconnect()

    raw_means = (mean_A, mean_B, mean_C)

    # process data
    # remove outliers
    values_A = remove_outliers(values_A)
    values_B = remove_outliers(values_B)
    values_C = remove_outliers(values_C)
    # smoothen data
    smoothed_A = moving_average(values_A)
    smoothed_B = moving_average(values_B)
    smoothed_C = moving_average(values_C)

    # Fit line or process further if needed
    coeffs_A = np.polyfit(range(len(smoothed_A)), smoothed_A, 1)
    coeffs_B = np.polyfit(range(len(smoothed_B)), smoothed_B, 1)
    coeffs_C = np.polyfit(range(len(smoothed_C)), smoothed_C, 1)

    coeffs = {"A": coeffs_A, "B": coeffs_B, "C": coeffs_C}
    smoothed_data = {"A": smoothed_A, "B": smoothed_B, "C": smoothed_C}

    centre_idx = int(np.round(len(smoothed_A) / 2))

    # Calculate predicted value at 'centre' using the fit: y = a*x + b
    val_A = coeffs_A[0] * centre_idx + coeffs_A[1]
    val_B = coeffs_B[0] * centre_idx + coeffs_B[1]
    val_C = coeffs_C[0] * centre_idx + coeffs_C[1]
    
    prev_coeffs = {}
    with open(output_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith("Loadcell") and 'a =' in line and 'b =' in line:
                parts = line.split(':')
                label = parts[0].split()[-1]
                a_val, b_val = map(float, [v.split('=')[1].strip() for v in parts[1].split(',')])
                prev_coeffs[label] = (a_val, b_val)
              
    # Compute forces using existing calibration coefficients
    force_A = (val_A - prev_coeffs['A'][1])/prev_coeffs['A'][0]
    force_B = (val_B - prev_coeffs['B'][1])/prev_coeffs['B'][0]
    force_C = (val_C - prev_coeffs['C'][1])/prev_coeffs['C'][0]

    plate_forces = {"A": force_A, "B": force_B, "C": force_C}

    # Append results to calibration file
    with open(output_file, 'a') as f:
        f.write("\n# Plate forces \n")
        for label in ["A", "B", "C"]:
            f.write(f"Loadcell {label} plate force: {plate_forces[label]:.3f}\n")
           
    print(f"[INFO] Plate forces appended to {output_file}")

    return raw_means, smoothed_data, coeffs

def make_calibration_callback(ax, canvas, figure, session):
    def calibration_callback(count, val_A, val_B, val_C):
        print(f"[CALLBACK] Sample {count}: A={val_A:.2f}, B={val_B:.2f}, C={val_C:.2f}")

        session["calibration_data"]["A"].append(val_A)
        session["calibration_data"]["B"].append(val_B)
        session["calibration_data"]["C"].append(val_C)

        # Optional: live plot update during acquisition
        ax.clear()
        ax.plot(session["calibration_data"]["A"], label="A")
        ax.plot(session["calibration_data"]["B"], label="B")
        ax.plot(session["calibration_data"]["C"], label="C")
        ax.legend()
        canvas.draw()

    return calibration_callback


if __name__ == "__main__":
    #zero_offset_calibration()
    #loadcell_calibration()
    plate_calibration()