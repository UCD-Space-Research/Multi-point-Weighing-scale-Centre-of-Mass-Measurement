from PyQt6.QtCore import QObject, pyqtSignal
import time

class DataAcquisitionWorker(QObject):
    data_received = pyqtSignal(float, float, float, int)
    finished = pyqtSignal()

    def __init__(self, daq, samples=120, delay=0.05):
        super().__init__()
        self.daq = daq
        self.samples = samples
        self.delay = delay
        self._running = True

    def run(self):
        count = 0
        self.daq.connect()
        _ = self.daq.read_data()  # discard first line

        while count < self.samples and self._running:
            data_line = self.daq.read_data()
            if data_line:
                try:
                    values = data_line.rstrip(',').split(',')
                    if len(values) == 3:
                        values = list(map(float, values))
                        self.data_received.emit(values[0], values[1], values[2], count)
                        count += 1
                except ValueError:
                    pass
            time.sleep(self.delay)

        self.daq.disconnect()
        self.finished.emit()

    def stop(self):
        self._running = False
