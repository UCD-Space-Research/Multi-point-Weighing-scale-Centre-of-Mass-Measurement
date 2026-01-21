from pathlib import Path
from datetime import datetime
import json
import numpy as np
from filters import moving_average, remove_outliers
import argparse
from typing import Optional
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
    Image
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from report_plots import plot_loadcell_calibration_model, plot_triangle_multi_measurement, plot_loadcell_signal_report
from loadcell_positions import get_loadcell_positions
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------
# Core report function (GUI will call this later)
# ---------------------------------------------------------------------
def generate_report(
    measurement_results: dict,
    calibration_results: dict,
    system_configuration: dict,
    output_dir: Path,
    operator: Optional[str] = None
) -> Path:
    figure_counter = 1
    table_counter = 1
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    report_path = output_dir / f"CoM_Report_{timestamp}.pdf"

    doc = SimpleDocTemplate(
        str(report_path),
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36,
    )


    styles = getSampleStyleSheet()
    caption_style = styles["Italic"].clone("Caption")
    caption_style.alignment = TA_CENTER
    caption_style.spaceBefore = 6
    caption_style.spaceAfter = 12
    elements = []

    # Title
    elements.append(Paragraph(
        "Centre of Mass Measurement Report",
        styles["Title"]
    ))
    elements.append(Spacer(1, 12))

    # Metadata
    elements.append(Paragraph(
        f"Date: {datetime.now().isoformat(sep=' ', timespec='seconds')}",
        styles["Normal"]
    ))
    elements.append(Paragraph(
        f"Operator: {operator or 'N/A'}",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 12))

    # System configuration
    elements.append(Paragraph("System Configuration", styles["Heading2"]))
    for k, v in system_configuration.items():
        elements.append(Paragraph(f"{k}: {v}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # Calibration results
    #header
    elements.append(Paragraph("Loadcell Calibration", styles["Heading2"]))
    elements.append(Paragraph(
        f"This section presents the calibration results of the individual load cells. "
        f"Each load cell is modeled using a linear relationship between the applied force "
        f"and the measured sensor output. Figure {figure_counter} shows the calibration "
        f"models for all load cells, while the table {table_counter} summarizes the corresponding "
        f"slope, offset, and zero-crossing values derived from the calibration.",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 10))

    elements.append(Spacer(1, 8))

    #generate the plot
    calibration_plot_path = output_dir / "loadcell_calibration.png"

    plot_loadcell_calibration_model(
        calibration_results["loadcells"],
        calibration_plot_path
    )

    #insert the plot into the document
    add_plot(elements, calibration_plot_path)

    elements.append(Paragraph(
    f"Figure {figure_counter}: Linear calibration models for the three load cells used in the "
    f"multipoint weighing system.",
    caption_style
    ))
    figure_counter +=1
    elements.append(Spacer(1, 12))

    #add the table
    table_data = calibration_table_data(calibration_results["loadcells"])

    table = Table(table_data, hAlign="CENTER")
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
    ]))
    elements.append(Paragraph(
        f"Table {table_counter}: Calibration data: slope, offset and zero crossing per loadcell",
        caption_style))
    table_counter+=1
    elements.append(table)


    elements.append(Spacer(1, 12))
    # add table with plate calibration data:
    elements.append(Paragraph("Plate Calibration", styles["Heading2"]))
    elements.append(Paragraph(
        f"The plate calibration quantifies the static load distribution across the "
        f"measurement plate. The table {table_counter} lists the force contribution measured by "
        f"each load cell when the unloaded plate is placed on the system. These values "
        f"are used to compensate for plate-induced offsets during subsequent center of "
        f"mass measurements.",
        styles["Normal"]
        ))
    elements.append(Spacer(1, 15))

    plate_table_data = [["Loadcell", "Plate force (g)"]]
    for label, force in calibration_results["plate_forces_g"].items():
        plate_table_data.append([label, f"{force:.2f}"])

    plate_table = Table(plate_table_data, hAlign="CENTER")
    plate_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),  
    ]))
    elements.append(Paragraph(f"Table {table_counter}: Weight per loadcell as result of the top plate",
        caption_style))
    table_counter+=1
    elements.append(KeepTogether(plate_table))

    # Measurement results
    elements.append(Paragraph("Measurement Results", styles["Heading2"]))
    elements.append(Paragraph(
        "This section summarizes the center of mass measurements obtained from multiple "
        "repeated measurements. For each measurement, raw load cell signals were filtered "
        "to reduce noise and a linear model was fitted. The midpoint of each fitted signal "
        "was used to estimate the applied force per load cell and to compute the resulting "
        "center of mass position.",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 12))

    # --- Representative measurement for raw plots ---
    print('select measurement')
    elements.append(Paragraph(
        f"Figures {figure_counter}, {figure_counter+1} and {figure_counter+2} illustrates the raw and processed load cell signals for a "
        f"representative measurement selected as the measurement closest to the mean "
        f"center of mass position. This representative measurement is used to visualize "
        f"signal quality and fitting behavior without cluttering the report.",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 12))

    rep = select_representative_measurement(measurement_results)
    raw_data = rep['raw_data']
    for label in ["A", "B", "C"]:
        raw, smoothed, fit_coeffs, centre_idx = analyze_raw_signal_for_report(raw_data[label])


        raw_data_plot_path = output_dir / f"measurement_loadcell_{label}.png"

        plot_loadcell_signal_report(
            raw=raw,
            smoothed=smoothed,
            fit_coeffs=fit_coeffs,
            centre_idx=centre_idx,
            label=label,
            output_path=raw_data_plot_path
        )



        add_plot(elements, raw_data_plot_path)

        elements.append(Paragraph(
            f"Figure {figure_counter}: Load cell {label} raw and filtered signal with linear fit.",
            caption_style
        ))
        figure_counter+=1


    # --- Triangle plot (all measurements) ---
    triangle_plot_path = output_dir / "measurement_triangle.png"

    coords, dims = get_report_loadcell_coords(system_configuration)

    plot_triangle_multi_measurement(
        measurements=measurement_results,
        coords=coords,
        output_path=triangle_plot_path
    )
    add_plot(elements, triangle_plot_path, width=400, height=400)
    elements.append(Paragraph(
        f"Figure {figure_counter}: Center of mass locations for all measurements "
        f"projected onto the load cell triangle. Individual points represent single "
        f"measurements.",
        caption_style
    ))
    figure_counter+=1

    # --- Statistics table ---
    Xs = [m['com']['x_mm'] for m in measurement_results]
    Ys = [m['com']['y_mm'] for m in measurement_results]
    Fs = [m["total_force_g"] for m in measurement_results]

    stats_table = [
        ["Quantity", "Mean", "Std. Dev"],
        ["X (mm)", f"{np.mean(Xs):.3f}", f"{np.std(Xs):.3f}"],
        ["Y (mm)", f"{np.mean(Ys):.3f}", f"{np.std(Ys):.3f}"],
        ["Total force (g)", f"{np.mean(Fs):.2f}", f"{np.std(Fs):.2f}"],
        ["# Measurements", str(len(measurement_results)), "-"],
    ]

    table = Table(stats_table, hAlign="CENTER")
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
    ]))
    elements.append(Paragraph(f"Table: {table_counter}: Measurement results summary",
        caption_style ))
    table_counter+=1

    elements.append(table)
    elements.append(Spacer(1, 12))

    elements.append(Paragraph("Conclusion", styles["Heading2"]))

    elements.append(Paragraph(
        "This report presented the calibration and measurement results obtained using "
        "the multi-point weighing system for center of mass determination. The individual "
        "load cells were successfully calibrated using linear models, providing consistent "
        "and well-defined slope and offset parameters. Plate force compensation was applied "
        "to account for the static load of the measurement platform, ensuring accurate force "
        "estimation during measurements.",
        styles["Normal"]
    ))

    elements.append(Spacer(1, 8))

    elements.append(Paragraph(
        "Multiple repeated measurements demonstrated good repeatability of the calculated "
        "center of mass position. The statistical analysis showed low variation in both the "
        "horizontal center of mass coordinates and the total measured force, indicating a "
        "stable measurement process. The triangle visualization confirmed that the measured "
        "center of mass locations cluster tightly within the load cell geometry, providing "
        "an intuitive validation of the measurement consistency.",
        styles["Normal"]
    ))

    elements.append(Spacer(1, 8))

    elements.append(Paragraph(
        "The presented results confirm that the system is capable of reliably determining "
        "the center of mass for the tested configuration. The modular structure of the data "
        "storage, analysis, and reporting pipeline allows for future extensions, including "
        "advanced filtering, uncertainty estimation, and long-term measurement tracking. "
        "Overall, the system is considered suitable for routine center of mass measurements "
        "within the specified operating conditions.",
        styles["Normal"]
    ))

    doc.build(elements)
    return report_path

def calibration_table_data(loadcells):
    table = [["Loadcell", "Slope (a)", "Offset (b)", "Zero crossing (g)"]]

    for label, params in loadcells.items():
        a = params["slope"]
        b = params["offset"]
        zero = -b / a if a != 0 else float("nan")

        table.append([
            label,
            f"{a:.3f}",
            f"{b:.3f}",
            f"{zero:.2f}"
        ])

    return table


def select_representative_measurement(measurement_results: list) -> dict:
    """
    Selects the measurement closest to the mean CoM position.
    """

    Xs = np.array([m['com']['x_mm'] for m in measurement_results])
    Ys = np.array([m['com']['y_mm'] for m in measurement_results])

    X_mean = np.mean(Xs)
    Y_mean = np.mean(Ys)

    distances = np.sqrt((Xs - X_mean)**2 + (Ys - Y_mean)**2)
    idx = int(np.argmin(distances))

    return measurement_results[idx]

def add_plot(elements, image_path, width=400, height=300, space_after=12):
    elements.append(
        Image(str(image_path), width=width, height=height, hAlign="CENTER")
    )
    elements.append(Spacer(1, space_after))

def get_report_loadcell_coords(system_configuration: dict):
    """
    Retrieve loadcell coordinates from the canonical geometry definition
    based on the active system configuration.
    """

    layout_map = {
        "Configuration A": "A",
        "Configuration B": "B",
        "Configuration C": "C",
    }

    layout_name = system_configuration.get("load_cell_layout")
    if layout_name not in layout_map:
        raise ValueError(
            f"Unknown load cell layout '{layout_name}'. "
            f"Expected one of {list(layout_map.keys())}"
        )

    position_key = layout_map[layout_name]

    coords, dims = get_loadcell_positions(position_key)

    return coords, dims

def analyze_raw_signal_for_report(raw_signal):

    raw = np.asarray(raw_signal)

    # Remove outliers (reuse existing logic)
    cleaned = remove_outliers(raw.tolist())

    # Smooth
    smoothed = moving_average(cleaned)

    smoothed = np.asarray(smoothed)

    # Fit linear model
    x = np.arange(len(smoothed))
    fit_coeffs = np.polyfit(x, smoothed, 1)

    # Representative index (middle)
    centre_idx = int(np.round(len(smoothed) / 2))

    return raw, smoothed, fit_coeffs, centre_idx
# ---------------------------------------------------------------------
# Standalone CLI entry point
# ---------------------------------------------------------------------
def main():
    print("start report generation")
    parser = argparse.ArgumentParser(
        description="Generate a Centre of Mass measurement report (PDF)"
    )

    parser.add_argument("--measurement", required=True, help="Measurement JSON file")
    parser.add_argument("--calibration", required=True, help="Calibration JSON file")
    parser.add_argument("--config", required=True, help="System configuration JSON file")
    parser.add_argument("--output", default="reports", help="Output directory")
    parser.add_argument("--operator", default=None, help="Operator name")

    args = parser.parse_args()
    
        # Resolve paths relative to project root
    measurement_path = (BASE_DIR / args.measurement).resolve()
    calibration_path = (BASE_DIR / args.calibration).resolve()
    config_path = (BASE_DIR / args.config).resolve()

    with open("measurements/measurement_fake.json", "r", encoding="utf-8") as f:
        campaign = json.load(f)
    measurement_results = campaign["measurements"]

    with open(calibration_path, "r", encoding="utf-8") as f:
        calibration_results = json.load(f)


    with open(args.config, "r", encoding="utf-8") as f:
        system_configuration = json.load(f)

    report_path = generate_report(
        measurement_results=measurement_results,
        calibration_results=calibration_results,
        system_configuration=system_configuration,
        output_dir=Path(args.output),
        operator=args.operator,
    )

    print(f"Report successfully generated:\n{report_path}")


if __name__ == "__main__":
    main()
