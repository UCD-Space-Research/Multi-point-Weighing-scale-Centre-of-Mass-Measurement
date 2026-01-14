import serial
import time
import numpy as np
import serial.tools.list_ports
import time
# for windows: COM4
# for mac use: /dev/tty.usbserial-1130




class DataAcquisition:
    def __init__(self, port=None, baudrate=9600, timeout=1):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None

    def find_arduino_port(baudrate=9600, timeout=1, probe=True):
    """
    Scan serial ports and try to find an Arduino/SparkFun board.
    Returns the port name or None.
    """

    ports = serial.tools.list_ports.comports()

    for port in ports:
        # Heuristic filters (works for Arduino, SparkFun, CH340, FTDI, etc.)
        desc = (port.description or "").lower()
        manu = (port.manufacturer or "").lower()

        if any(x in desc for x in ["arduino", "usb serial", "ch340", "ftdi"]) or \
           any(x in manu for x in ["arduino", "sparkfun"]):

            print(f"[INFO] Candidate port found: {port.device}")

            if not probe:
                return port.device

            # Optional probing: open port and see if it responds
            try:
                ser = serial.Serial(port.device, baudrate, timeout=timeout)
                time.sleep(2)  # allow Arduino reset

                ser.reset_input_buffer()
                ser.write(b'R\n')
                line = ser.readline().decode("utf-8").strip()
                ser.close()

                if line:
                    print(f"[INFO] Arduino responded on {port.device}")
                    return port.device

            except Exception:
                pass

    return None




    def connect(self):
        if self.port is None:
            self.port = find_arduino_port(
                baudrate=self.baudrate,
                timeout=self.timeout,
                probe=True
            )

        if self.port is None:
            raise RuntimeError("No Arduino-compatible serial device found.")



        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
            time.sleep(2)  # Give some time for the connection to settle
            print(f"[INFO] Connected to {self.port} at {self.baudrate} baud.")
        except serial.SerialException as e:
            print(f"[ERROR] Could not open serial port: {e}")

    def disconnect(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("[INFO] Serial connection closed.")

    def read_data(self):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(b'R\n')  # Send request for data
                line = self.ser.readline().decode("utf-8").strip()  # Read reply
                if line:
                    print(f"[DATA] {line}")
                    return line
            except Exception as e:
                print(f"[ERROR] Failed to read data: {e}")
        else:
            print("[WARNING] Serial port not connected.")
        return None
    
    def flush(self):
        if self.ser:
            self.ser.reset_input_buffer()

    def collect_samples(daq, samples=120, callback=None):
        daq.flush() # <-- flush buffer before starting new measurement
        values_A, values_B, values_C = [], [], []

        count = 0
        print(f"[INFO] Starting new data collection. Target samples: {samples}")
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
                        # Call the callback with the latest sample number and values
                        if callback:
                            callback(count, values[0], values[1], values[2])
                    else:
                        print(f"[WARNING] Expected 3 values, got {len(values)}: {values}")
                except ValueError:
                    print(f"[WARNING] Could not convert data: {data_line}")
        print(f"[INFO] Data collection complete. Total samples collected: {count}")
        return np.mean(values_A), np.mean(values_B), np.mean(values_C), values_A, values_B, values_C



if __name__ == "__main__":
    daq = DataAcquisition()
    daq.connect()

    try:
        while True:
            data = daq.read_data()
            if data:
                print(f"Received: {data}")
    except KeyboardInterrupt:
        print("\n[INFO] Stopping data acquisition.")
        daq.disconnect()
