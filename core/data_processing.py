import numpy as np


class DataProcessor:
    def __init__(self, calibration_factors=None, positions=None):
        """
        calibration_factors: list or np.array of calibration factors per load cell
        positions: list of (x, y) positions for each load cell
        """
        self.calibration_factors = calibration_factors  # e.g. [1.02, 0.98, 1.00, 1.01]
        self.positions = positions  # e.g. [(0,0), (1,0), (1,1), (0,1)]

    def apply_calibration(self, raw_values):
        """
        Apply calibration factors to raw load cell readings.
        raw_values: list of raw readings
        Returns: calibrated values
        """
        if self.calibration_factors is None:
            raise ValueError("Calibration factors not set.")

        calibrated_values = np.array(raw_values) * np.array(self.calibration_factors)
        return calibrated_values

    def compute_center_of_mass(self, weights):
        """
        Compute center of mass based on calibrated weights and load cell positions.
        weights: list or np.array of weights from load cells
        Returns: (x_com, y_com, total_weight)
        """
        if self.positions is None:
            raise ValueError("Load cell positions not set.")

        weights = np.array(weights)
        total_weight = np.sum(weights)
        if total_weight == 0:
            return (0, 0, 0)

        x_positions = np.array([pos[0] for pos in self.positions])
        y_positions = np.array([pos[1] for pos in self.positions])

        x_com = np.sum(x_positions * weights) / total_weight
        y_com = np.sum(y_positions * weights) / total_weight

        return (x_com, y_com, total_weight)

    def parse_data_string(self, data_string):
        """
        Parses a comma-separated string of numbers into a list of floats.
        data_string: "123.4, 567.8, 910.1, 234.5"
        Returns: list of floats
        """
        try:
            values = [float(value.strip()) for value in data_string.split(",")]
            return values
        except ValueError as e:
            print(f"[ERROR] Failed to parse data string: {e}")
            return []


if __name__ == "__main__":
    # Example test
    processor = DataProcessor(
        calibration_factors=[1.02, 0.98, 1.00, 1.01],
        positions=[(0, 0), (1, 0), (1, 1), (0, 1)]
    )

    raw = [100.0, 102.0, 98.0, 101.0]
    calibrated = processor.apply_calibration(raw)
    x_com, y_com, total_weight = processor.compute_center_of_mass(calibrated)

    print(f"Calibrated: {calibrated}")
    print(f"Center of Mass: ({x_com:.2f}, {y_com:.2f}), Total Weight: {total_weight:.2f}")
