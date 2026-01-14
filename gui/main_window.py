from PyQt6 import QtWidgets, QtCore
from PyQt6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit,
    QPushButton, QLabel, QWidget, QGroupBox, QFileDialog, QMessageBox, QDialog, QVBoxLayout, QTabWidget, QApplication 
)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import QThread
from core import calibration
from core import data_acquisition
from core import com_calculations
from gui import plot
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import sys


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Center of Mass Measurement Tool")
        self.setGeometry(100, 100, 1200, 800)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        # Input Area
        input_area = self.create_input_area()
        main_layout.addWidget(input_area, 1)

        # Output Area
        output_area = self.create_output_area()
        main_layout.addWidget(output_area, 3)

    
        self.values_output_A = []
        self.values_output_B = []
        self.values_output_C = []


        self.canvas_list = [] 

        self.calibration_session = {
            "known_weight": 493.0,
            "coeffs": {},
            "calibration_data": {
                "A": [],
                "B": [],
                "C": []
            }
        }
        self.coeffs = {"A": None, "B": None, "C": None}  


    def start_data_acquisition(self, samples=120):
        self.clear_live_plot()  # if you want to reset plots at each run

        self.worker_thread = QThread()
        self.worker = DataAcquisitionWorker(self.daq, samples)
        self.worker.moveToThread(self.worker_thread)

        self.worker.data_received.connect(self.update_live_plot)
        self.worker.finished.connect(self.worker_thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)

        self.worker_thread.started.connect(self.worker.run)
        self.worker_thread.start()




    def create_input_area(self):
        input_box = QGroupBox("Input Area")
        layout = QVBoxLayout()

        form_layout = QFormLayout()
        self.config_combo = QtWidgets.QComboBox()
        self.config_combo.addItems(["A", "B", "C"])

        # calibration file row with browse button
        calibration_layout = QHBoxLayout()
        self.calibration_input = QLineEdit()
        calibration_browse_button = QPushButton("Browse")
        calibration_browse_button.clicked.connect(self.browse_calibration_file)
        calibration_layout.addWidget(self.calibration_input)
        calibration_layout.addWidget(calibration_browse_button)

        self.samples_input = QLineEdit()
        self.testname_input = QLineEdit()
        self.engineer_input = QLineEdit()
        self.location_input = QLineEdit()

        form_layout.addRow("Load Cell Config*", self.config_combo)
        form_layout.addRow("Calibration File*", calibration_layout)
        form_layout.addRow("Nr of Samples*", self.samples_input)
        form_layout.addRow("Test Name", self.testname_input)
        form_layout.addRow("Test Engineer", self.engineer_input)
        form_layout.addRow("Test Location", self.location_input)

        layout.addLayout(form_layout)
        # Add logo here
        logo_label = QLabel()
        pixmap = QPixmap("ucd.jpg")  # <-- your logo file path
        pixmap = pixmap.scaledToWidth(200)  # optionally scale it to a reasonable width
        logo_label.setPixmap(pixmap)
        logo_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo_label)

        # Buttons
        self.calibrate_button = QPushButton("Calibrate")
        self.calibrate_button.clicked.connect(self.open_calibration_dialog)
        self.single_measure_button = QPushButton("Process Single Measurement")
        self.single_measure_button.clicked.connect(self.process_single_measurement)
        self.save_button = QPushButton("Save Measurement")
        self.save_button.clicked.connect(self.save_measurement)
        self.average_button = QPushButton("Average Measurements")
        self.average_button.clicked.connect(self.average_measurements)
        self.report_button = QPushButton("Generate Report")

        layout.addWidget(self.calibrate_button)
        layout.addWidget(self.single_measure_button)
        layout.addWidget(self.save_button)
        layout.addWidget(self.average_button)
        layout.addWidget(self.report_button)

        input_box.setLayout(layout)
        return input_box

    def open_calibration_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Select Calibration Type")
        dialog.setFixedSize(250, 200)

        layout = QVBoxLayout()

        loadcell_btn = QPushButton("Calibrate Loadcells")
        loadcell_btn.clicked.connect(lambda: self.run_loadcell_calibration(dialog))
        layout.addWidget(loadcell_btn)

        plate_btn = QPushButton("Calibrate Plate")
        plate_btn.clicked.connect(lambda: self.run_plate_calibration(dialog))
        layout.addWidget(plate_btn)

        dialog.setLayout(layout)
        dialog.exec()

    def run_loadcell_calibration(self, parent_dialog):
        parent_dialog.close()
        # Prompt user for known calibration weight
        weight, ok = QtWidgets.QInputDialog.getDouble(
            self,
            "Calibration Weight",
            "Enter known calibration weight in grams:",
            decimals=2,
            min=0.0,
            value=493.0  # default value
        )
        if not ok:
            return  # User cancelled dialog
        QMessageBox.information(self, "Calibration", f"Starting calibration with {weight:.2f} g...")
        self.clear_live_plot()
        self.clear_output_tab()
        output_plot = plot.create_output_plot_canvas(num_axes=1)
        self.output_tab_layout.addWidget(output_plot["canvas"])
        # Reset data structures
        self.calibration_session = {
            "known_weight": weight,  # Your known weight value
            "calibration_data": {"A": [], "B": [], "C": []},
            "coeffs": {"A": [0, 0], "B": [0, 0], "C": [0, 0]}  # Initialize as lists
        }
    
        try:
            

            # Run calibration - ensure this returns (slope, intercept) as lists
            raw_coeffs, cal_data  = calibration.loadcell_calibration(known_weight=weight,
                callback=lambda count, a, b, c: self.update_live_plot(count, a, b, c)
            )
        
            # Store results directly (no type conversion needed)
            self.calibration_session["calibration_data"] = cal_data
            self.calibration_session["coeffs"] = raw_coeffs
        


            # Plot results
            plot.plot_loadcell_calibration_on_output_tab(
                output_plot["axes"][0],
                output_plot["canvas"],
                output_plot["fig"],
                self.calibration_session["calibration_data"],
                self.calibration_session["coeffs"],
                self.calibration_session["known_weight"]
            )


        
            QMessageBox.information(self, "Success", "Calibration completed successfully!")
        
        except Exception as e:
            print(f"Calibration error: {e}")  # Debug output
            QMessageBox.critical(
                self, 
                "Calibration Failed",
                f"Calibration failed:\n{str(e)}\n\nRaw plots may still work."
            )

    def run_plate_calibration(self, dialog):
        dialog.close()
        QMessageBox.information(self, "Plate Calibration", "Place plate on loadcell and press OK")

        # Clear previous plots
        self.clear_live_plot()
        self.clear_output_tab()
        output_plot = plot.create_output_plot_canvas(num_axes=3)
        self.output_canvas = output_plot["canvas"]
        self.fig_output = output_plot["fig"]
        self.ax_output_A, self.ax_output_B, self.ax_output_C = output_plot["axes"]

        self.output_tab_layout.addWidget(self.output_canvas)

        (means, smoothed_data, coeffs) = calibration.plate_calibration(callback=lambda count, a, b, c: self.update_live_plot(count, a, b, c))
            

        plot.plot_plate_calibration_on_output_tab(
            self.ax_output_A, self.ax_output_B, self.ax_output_C, 
            self.output_canvas, 
            self.fig_output, 
            smoothed_data, coeffs
        )

        QMessageBox.information(self, "Plate Calibration", "Calibration complete.")


    def browse_calibration_file(self):
        file_dialog = QFileDialog()
        file_path, _ = file_dialog.getOpenFileName(
            self,
            "Select Calibration File",
            "",
            "Calibration Files (*.csv *.json *.txt);;All Files (*)"
        )
        if file_path:
            self.calibration_input.setText(file_path)

    def process_single_measurement(self):
        calib_file = self.calibration_input.text().strip()
        if not calib_file:
            QMessageBox.warning(
                self,
                "Missing Calibration File",
                "Please select a calibration file before proceeding with a measurement."
            )
            return  # stop the function here
        config_key = self.config_combo.currentText().strip().upper()    
        
        samples = int(self.samples_input.text())

        try:
            self.clear_live_plot()
            self.clear_output_tab()

            output_plot = plot.create_output_plot_canvas(num_axes=4, grid=True)
            self.output_tab_layout.addWidget(output_plot["canvas"])

            (X_c, Y_c, total_force, X, Y, coords,
            smoothed_A, smoothed_B, smoothed_C,
            coeffs_A, coeffs_B, coeffs_C) = com_calculations.compute_center_of_mass(
                port="/dev/tty.usbserial-130",
                baudrate=9600,
                samples=samples,
                calib_file=calib_file,
                config_key=config_key,
                callback=self.update_live_plot
            )



            self.coord_label.setText(
                f"X: {X_c*1000:.2f} mm\nY: {Y_c*1000:.2f} mm\nWeight: {total_force:.2f} g")

            # Plot smoothed signals
            for i, (data, coeff, label) in enumerate(zip(
                    [smoothed_A, smoothed_B, smoothed_C],
                    [coeffs_A, coeffs_B, coeffs_C],
                    ['A', 'B', 'C'])):

                ax = output_plot["axes"][i]
                ax.clear()
                ax.plot(data, label=f"Smoothed {label}")
                fit = coeff[0] * np.arange(len(data)) + coeff[1]
                ax.plot(fit, 'k--', label='Fit')
                ax.set_title(f"Loadcell {label}")
                ax.legend()
                ax.grid(True)

            # Plot CoM triangle
            plot.plot_com_triangle(output_plot["axes"][3], coords, X, Y)

            output_plot["fig"].tight_layout()
            output_plot["canvas"].draw()

            self.X_c = X_c*1000
            self.Y_c = Y_c*1000

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def save_measurement(self):
        if not hasattr(self, 'X_c') or not hasattr(self, 'Y_c'):
            QMessageBox.warning(self, "Warning", "No measurement to save.")
            return

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Save Options")
        msg_box.setText("Choose how to save the measurement:")

        new_file_btn = QPushButton("New File")
        append_file_btn = QPushButton("Append Existing")

        msg_box.addButton(new_file_btn, QMessageBox.ButtonRole.AcceptRole)
        msg_box.addButton(append_file_btn, QMessageBox.ButtonRole.AcceptRole)
        msg_box.addButton(QMessageBox.StandardButton.Cancel)

        msg_box.exec()

        clicked_button = msg_box.clickedButton()

        if clicked_button == new_file_btn:
            filename, _ = QFileDialog.getSaveFileName(
                self,
                "Save New Measurement File",
                "",
                "Text Files (*.txt)"
            )
            if filename:
                with open(filename, 'w') as f:
                    f.write("# CoM Measurement Results\n")
                    f.write("# X (mm)\tY (mm)\n")
                    f.write(f"{self.X_c:.5f}\t{self.Y_c:.5f}\n")
                QMessageBox.information(self, "Saved", f"Measurement saved to {filename}")

        elif clicked_button == append_file_btn:
            filename, _ = QFileDialog.getOpenFileName(
                self,
                "Select Existing File to Append",
                "",
                "Text Files (*.txt)"
            )
            if filename:
                with open(filename, 'a') as f:
                    f.write(f"{self.X_c:.5f}\t{self.Y_c:.5f}\n")
                QMessageBox.information(self, "Saved", f"Measurement appended to {filename}")

        else:
            # User hit Cancel or closed the dialog — do nothing
            pass

    def average_measurements(self):
        # Prompt user to select a measurement file
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select Measurement File",
            "",
            "Text Files (*.txt)"
        )
        if not filename:
            return  # User canceled

        try:
            # Read data, skipping comments and header lines
            X_vals, Y_vals = [], []
            with open(filename, 'r') as file:
                for line in file:
                    stripped_line = line.strip()
                    if not stripped_line or stripped_line.startswith("#") or "X (m)" in stripped_line:
                        continue  # Skip comments, empty lines, and header line
                    parts = stripped_line.split()
                    if len(parts) >= 2:
                        X_vals.append(float(parts[0]))
                        Y_vals.append(float(parts[1]))
                if not X_vals or not Y_vals:
                    QMessageBox.warning(self, "No Data", "No valid measurements found in the file.")
                    return

            # Clear previous plots
            self.clear_output_tab()

            # Create new plot area
            output_plot = plot.create_output_plot_canvas(num_axes=1)
            self.output_canvas = output_plot["canvas"]
            self.fig_output = output_plot["fig"]
            ax = output_plot["axes"][0]
            self.output_tab_layout.addWidget(self.output_canvas)

            # Plot the boxplot
            plot.plot_measurement_boxplot(ax, self.output_canvas, self.fig_output, X_vals, Y_vals)

            QMessageBox.information(self, "Done", "Average boxplot generated.")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to process file:\n{str(e)}")




    def update_live_plot(self, count, val_A, val_B, val_C):
        plot.update_live_plot(
            self.values_A, self.values_B, self.values_C,
            self.line_A, self.line_B, self.line_C,
            self.ax_A, self.ax_B, self.ax_C,
            self.raw_canvas,
            count, val_A, val_B, val_C
            )
        self.sample_count_label.setText(f"Samples Collected: {count}")
        QApplication.processEvents()

    def clear_live_plot(self):
        plot.clear_live_plot(
            self.values_A, self.values_B, self.values_C,
            self.line_A, self.line_B, self.line_C,
            self.ax_A, self.ax_B, self.ax_C,
            self.raw_canvas
        )

    def clear_output_tab(self):
        # Remove widgets from layout
        while self.output_tab_layout.count():
            item = self.output_tab_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        # Clear references if needed
        self.output_canvas = None
        self.fig_output = None
        self.ax_output_A = None
        self.ax_output_B = None
        self.ax_output_C = None

    def create_output_area(self):
        self.output_area = QGroupBox("Output Area")
        main_layout = QVBoxLayout()

        self.coord_label = QLabel("X coord:       Y coord:       Weight:")
        self.sample_count_label = QLabel("Samples Collected: 0")
        main_layout.addWidget(self.coord_label)
        main_layout.addWidget(self.sample_count_label)
        tabs = QTabWidget()

        # Tab 1: Raw Data
        raw_tab = QWidget()
        raw_layout = QVBoxLayout()

        self.raw_figure = Figure(figsize=(6, 8))
        self.raw_canvas = FigureCanvas(self.raw_figure)
        raw_layout.addWidget(self.raw_canvas)

        self.ax_A = self.raw_figure.add_subplot(311)
        self.ax_B = self.raw_figure.add_subplot(312)
        self.ax_C = self.raw_figure.add_subplot(313)

        for ax, title in zip([self.ax_A, self.ax_B, self.ax_C], ["A", "B", "C"]):
            ax.set_title(f"Load Cell {title}")
            ax.set_ylabel("Raw Value")
        self.ax_C.set_xlabel("Sample Number")

        self.values_A, self.values_B, self.values_C = [], [], []
        self.line_A, = self.ax_A.plot([], [], 'k-')
        self.line_B, = self.ax_B.plot([], [], 'k-')
        self.line_C, = self.ax_C.plot([], [], 'k-')

        self.raw_figure.tight_layout()
        raw_tab.setLayout(raw_layout)
        tabs.addTab(raw_tab, "Raw Data")

        # Tab 2: Output Tab
        output_tab = QWidget()
        self.output_tab_layout = QVBoxLayout()  # store as attribute for access later
        output_tab.setLayout(self.output_tab_layout)
        tabs.addTab(output_tab, "processed data")

        main_layout.addWidget(tabs)
        self.output_area.setLayout(main_layout)
        return self.output_area



def run_app():
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
