from pathlib import Path
from dummy_data import generate_dummy_measurement
from Com_Analysis import analyze_measurement
from report_plots import plot_loadcell_signal_report
from loadcell_positions import get_loadcell_positions

# Dummy calibration (from your real numbers)
calibration_coeffs = {
    "A": (217.39, 197464.0),
    "B": (211.58, 122400.3),
    "C": (216.65, 194358.1),
}

plate_forces = {
    "A": 2042.3,
    "B": 857.7,
    "C": 840.7,
}

coords, _ = get_loadcell_positions("A")

# Generate dummy data
values_A, values_B, values_C = generate_dummy_measurement()

# Run analysis
results = analyze_measurement(
    values_A,
    values_B,
    values_C,
    calibration_coeffs,
    plate_forces,
    coords
)

# Output folder
out = Path("test_plots")
out.mkdir(exist_ok=True)

# Generate plots
for label in ["A", "B", "C"]:
    plot_loadcell_signal_report(
        raw=results["raw"][label],
        smoothed=results["smoothed"][label],
        fit_coeffs=results["fit_coeffs"][label],
        centre_idx=results["centre_index"],
        label=label,
        output_path=out / f"loadcell_{label}.png"
    )

print("Dummy analysis and plots generated.")
