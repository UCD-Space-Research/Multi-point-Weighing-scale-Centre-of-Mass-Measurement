# this script generates the plots that are used for the automatically generated report.

import matplotlib.pyplot as plt
import numpy as np



import matplotlib.pyplot as plt
import numpy as np


def plot_loadcell_calibration_model(calibration_data, output_path):

    fig, ax = plt.subplots(figsize=(7, 5))

    colors = {"A": "green", "B": "blue", "C": "orange"}

    # synthetic force range for visualisation
    force_g = np.linspace(0, 3000, 100)

    for label, params in calibration_data.items():
        a = params["slope"]
        b = params["offset"]

        signal = a * force_g + b

        ax.plot(
            force_g,
            signal,
            label=f"Loadcell {label}: y = {a:.2f}x + {b:.1f}",
            color=colors.get(label, None),
            linewidth=2
        )

    ax.set_title("Loadcell Calibration Models")
    ax.set_xlabel("Applied Force (g)")
    ax.set_ylabel("Sensor Output")
    ax.grid(True)
    ax.legend()

    fig.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_loadcell_signal_report(
    raw,
    smoothed,
    fit_coeffs,
    centre_idx,
    label,
    output_path):


    raw = np.asarray(raw)
    smoothed = np.asarray(smoothed)

    x_raw = np.arange(len(raw))
    x_smooth = np.arange(len(smoothed))

    fig, ax = plt.subplots(figsize=(6, 4))

    ax.plot(x_raw, raw, color="gray", alpha=0.4, label="Raw signal")
    ax.plot(x_smooth, smoothed, color="blue", label="Filtered signal")

    fit_y = fit_coeffs[0] * x_smooth + fit_coeffs[1]
    ax.plot(x_smooth, fit_y, "--", color="red", label="Linear fit")

    ax.axvline(
        centre_idx,
        color="black",
        linestyle=":",
        label="Representative sample")

    ax.set_title(f"Loadcell {label} Signal")
    ax.set_xlabel("Sample index")
    ax.set_ylabel("Sensor output")
    ax.grid(True)
    ax.legend()

    fig.tight_layout()

    fig.savefig(output_path, dpi=300)
    plt.close(fig)



def plot_triangle_multi_measurement(
    measurements,
    coords,
    output_path):

    fig, ax = plt.subplots(figsize=(6, 6))

    # Plate geometry
    plate_width = 0.425
    plate_height = 0.325
    offset_x = plate_width / 2
    offset_y = plate_height / 2

    # Transform loadcell coordinates
    transformed_coords = [(x -offset_x, y-offset_y) for x, y in coords]

    # Draw plate outline
    ax.add_patch(
        plt.Rectangle(
            (-offset_x, -offset_y),
            plate_width,
            plate_height,
            fill=False,
            linestyle="--",
            edgecolor="gray"
        )
    )

    # Draw loadcell triangle
    xs = [p[0] for p in transformed_coords] + [transformed_coords[0][0]]
    ys = [p[1] for p in transformed_coords] + [transformed_coords[0][1]]
    ax.plot(xs, ys, "r--", label="Loadcell triangle")
    ax.plot(xs[:-1], ys[:-1], "bo", label="Loadcells")

    # Plot all CoM measurements
    Xs, Ys = [], []
    for m in measurements:
        X = m["com"]["x_mm"]/1000 # - offset_x
        Y = m["com"]["y_mm"]/1000 #- offset_y
        Xs.append(X)
        Ys.append(Y)
        ax.plot(X, Y, "o", alpha=0.5)

    # Mean CoM
    X_mean = np.mean(Xs)
    Y_mean = np.mean(Ys)
    ax.plot(X_mean, Y_mean, "k*", markersize=12, label="Mean CoM")

    # Formatting
    ax.set_title("Center of Mass – Multiple Measurements")
    ax.set_xlabel("X (mm) from plate center")
    ax.set_ylabel("Y (mm) from plate center")
    ax.axhline(0, color="gray", linewidth=0.5)
    ax.axvline(0, color="gray", linewidth=0.5)
    ax.set_aspect("equal")
    ax.grid(True, linestyle=":")
    ax.legend()

    fig.tight_layout()
    fig.savefig(output_path, dpi=200)
    plt.close(fig)

