import matplotlib
import numpy as np
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

def plot_loadcell_calibration_on_output_tab(output_ax, output_canvas, output_figure,
                                          calibration_data, coeffs, known_weight):
    output_ax.clear()
    
    colors = {'A': 'green', 'B': 'blue', 'C': 'yellow'}
    standard_forces = [0, known_weight, 2 * known_weight]
    
    for label in ["A", "B", "C"]:
        signals = calibration_data.get(label, [])
        
        if not signals or len(signals) < 2:  # Need at least 2 points to plot
            continue
            
        try:
            # Get coefficients - now guaranteed to be lists [a, b]
            a, b = coeffs.get(label, [0, 0])
            
            # Plot measured points
            points_to_plot = min(len(standard_forces), len(signals))
            output_ax.scatter(
                standard_forces[:points_to_plot],
                signals[:points_to_plot],
                color='red',
                marker='o',
                label=f'Measured {label}'
            )
            
            # Plot fitted line
            fit_x = np.linspace(0, 2*known_weight, 100)
            fit_y = a * fit_x + b
            output_ax.plot(
                fit_x, fit_y,
                color=colors[label],
                linestyle='--',
                label=f'Fit {label}: y={a:.2f}x+{b:.1f}'
            )
                
        except Exception as e:
            print(f"Error plotting {label}: {e}")
            # Fallback: just plot measurements
            points_to_plot = min(len(standard_forces), len(signals))
            output_ax.scatter(
                standard_forces[:points_to_plot],
                signals[:points_to_plot],
                color='red',
                marker='x',
                label=f'Measured {label} (no fit)'
            )

    output_ax.set_title("Load Cell Calibration Results")
    output_ax.set_xlabel("Applied Force (g)")
    output_ax.set_ylabel("Sensor Output")
    output_ax.legend()
    output_ax.grid(True)
    output_figure.tight_layout()
    output_canvas.draw()

def plot_single_measurement_on_output_tab(output_ax, output_canvas, output_figure, X, Y, total_force):
    output_ax.clear()

    output_ax.set_title("Center of Mass Measurement")
    output_ax.set_xlabel("X [mm]")
    output_ax.set_ylabel("Y [mm]")

    output_ax.scatter([X * 1000], [Y * 1000], s=total_force, c='magenta', label="Center of Mass")

    output_ax.legend()
    output_ax.grid(True)
    output_figure.tight_layout()
    output_canvas.draw()

def update_live_plot(values_A, values_B, values_C, line_A, line_B, line_C, ax_A, ax_B, ax_C, raw_canvas, count, val_A, val_B, val_C):
    values_A.append(val_A)
    values_B.append(val_B)
    values_C.append(val_C)

    line_A.set_data(range(len(values_A)), values_A)
    line_B.set_data(range(len(values_B)), values_B)
    line_C.set_data(range(len(values_C)), values_C)

    for ax, values in zip([ax_A, ax_B, ax_C], [values_A, values_B, values_C]):
        ax.relim()
        ax.autoscale_view()

    raw_canvas.draw()


def plot_plate_calibration_on_output_tab(ax_A, ax_B, ax_C, canvas, figure, smoothed_data, coeffs):
    colors = {'A': 'green', 'B': 'blue', 'C': 'orange'}
    axes = {'A': ax_A, 'B': ax_B, 'C': ax_C}

    for label in ['A', 'B', 'C']:
        ax = axes[label]
        ax.clear()  # Clear previous content

        data = smoothed_data[label]
        coeff = coeffs[label]
        x_vals = np.arange(len(data))
        fit_vals = coeff[0] * x_vals + coeff[1]

        ax.plot(x_vals, data, color=colors[label], label=f"Smoothed {label}")
        ax.plot(x_vals, fit_vals, linestyle='--', color=colors[label], label=f"Fit {label}")

        ax.set_title(f"Plate Calibration - Load Cell {label}")
        ax.set_xlabel("Sample Number")
        ax.set_ylabel("Signal")
        ax.grid(True)
        ax.legend()

    figure.tight_layout()
    canvas.draw()

def plot_com_triangle(ax, coords, X_com, Y_com):
    # Offsets to shift origin to center of plate
    plate_width = 0.425
    plate_height = 0.325
    offset_x = plate_width / 2
    offset_y = plate_height / 2

    # Transform coordinates
    transformed_coords = [(x - offset_x, y - offset_y) for x, y in coords]
    X_com_shifted = X_com - offset_x
    Y_com_shifted = Y_com - offset_y

    # Triangle points (closed loop)
    xs = [pt[0] for pt in transformed_coords] + [transformed_coords[0][0]]
    ys = [pt[1] for pt in transformed_coords] + [transformed_coords[0][1]]

    ax.clear()

    # Draw plate outline
    plate_rect = plt.Rectangle((-offset_x, -offset_y), plate_width, plate_height,
                               linewidth=1, edgecolor='gray', facecolor='none', linestyle='--')
    ax.add_patch(plate_rect)

    # Plot loadcell triangle and points
    ax.plot(xs, ys, 'r--', label='Loadcell Triangle')
    ax.plot([pt[0] for pt in transformed_coords], [pt[1] for pt in transformed_coords], 'bo', label='Loadcells')

    # Label loadcells
    labels = ['A', 'B', 'C']
    for (x, y), label in zip(transformed_coords, labels):
        ax.text(x, y, label, fontsize=9, ha='left', va='bottom', color='blue')

    # Plot CoM
    ax.plot(X_com_shifted, Y_com_shifted, 'ko', label='CoM')

    # Axes and limits
    ax.set_xlim(-offset_x, offset_x)
    ax.set_ylim(-offset_y, offset_y)

    # Title and labels
    ax.set_title("CoM Position (Centered Plate)")
    ax.set_xlabel("X (m) from center")
    ax.set_ylabel("Y (m) from center")

    # Center crosshairs
    ax.axhline(0, color='gray', linewidth=0.5)
    ax.axvline(0, color='gray', linewidth=0.5)

    # Grid and aspect
    ax.grid(True, linestyle=':', linewidth=0.5)
    ax.set_aspect('equal')

    # Legend
    ax.legend(loc='upper right')


def plot_measurement_boxplot(ax, canvas, fig, X_vals, Y_vals):
    ax.clear()

    data = [X_vals, Y_vals]
    ax.boxplot(data, vert=True, patch_artist=True, labels=['X (mm)', 'Y (mm)'])
    ax.set_title("Center of Mass Measurement Boxplot")
    ax.set_ylabel("Value (mm)")
    ax.grid(True)

    fig.tight_layout()
    canvas.draw()

def clear_live_plot(values_A, values_B, values_C, line_A, line_B, line_C, ax_A, ax_B, ax_C, raw_canvas):
    values_A.clear()
    values_B.clear()
    values_C.clear()

    for line in [line_A, line_B, line_C]:
        line.set_data([], [])

    for ax in [ax_A, ax_B, ax_C]:
        ax.relim()
        ax.autoscale_view()

    raw_canvas.draw()
    


def create_output_plot_canvas(num_axes=1, grid=False):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

    if grid:
        fig, axs = plt.subplots(2, 2, figsize=(8, 6))
        axs = axs.flatten()
        lines = []
        for ax in axs:
            ax.set_ylabel("Value")
            line, = ax.plot([], [], 'k-')
            lines.append(line)
        axs[-1].set_xlabel("Sample Number")
    else:
        fig = Figure(figsize=(6, 8))
        canvas = FigureCanvas(fig)
        axs = []
        lines = []
        for i in range(num_axes):
            ax = fig.add_subplot(num_axes, 1, i + 1)
            ax.set_ylabel("Value")
            axs.append(ax)
            line, = ax.plot([], [], 'k-')
            lines.append(line)
        if num_axes > 1:
            axs[-1].set_xlabel("Sample Number")
        fig.tight_layout()
        return {
            "canvas": canvas,
            "fig": fig,
            "axes": axs,
            "lines": lines
        }

    fig.tight_layout()
    canvas = FigureCanvas(fig)
    return {
        "canvas": canvas,
        "fig": fig,
        "axes": axs,
        "lines": lines
    }


def update_output_plot(values_A, values_B, values_C, line_A, line_B, line_C, ax_A, ax_B, ax_C, canvas):
    x_data = range(len(values_A))
    line_A.set_data(x_data, values_A)
    line_B.set_data(x_data, values_B)
    line_C.set_data(x_data, values_C)

    for ax in [ax_A, ax_B, ax_C]:
        ax.relim()
        ax.autoscale_view()

    canvas.draw()

def clear_output_plot(values_A, values_B, values_C, line_A, line_B, line_C, ax_A, ax_B, ax_C, canvas):
    values_A.clear()
    values_B.clear()
    values_C.clear()

    for line in [line_A, line_B, line_C]:
        line.set_data([], [])

    for ax in [ax_A, ax_B, ax_C]:
        ax.relim()
        ax.autoscale_view()

    canvas.draw()
