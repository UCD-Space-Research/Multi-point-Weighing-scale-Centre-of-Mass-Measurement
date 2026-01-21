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

    
    
    def find_arduino_port(self,baudrate=9600, timeout=1, probe=True):
        ports = serial.tools.list_ports.comports()

        print("[INFO] Available serial ports:")
        for p in ports:
            print(f"  - {p.device} | {p.description} | {p.manufacturer}")

        # Filter USB serial ports (macOS-safe)
        usb_ports = []
        for port in ports:
            desc = (port.description or "").lower()
            if (
                "usb" in desc
                or "serial" in desc
                or "uart" in desc
                or "wch" in desc
                or "cp210" in desc
                or "ch340" in desc
                or "ftdi" in desc
            ):
                usb_ports.append(port.device)

        if not usb_ports:
            return None

        # If only one USB serial device exists → trust it
        if len(usb_ports) == 1:
            print(f"[INFO] Using serial port {usb_ports[0]}")
            return usb_ports[0]

        # Optional probing if multiple devices exist
        if probe:
            for device in usb_ports:
                try:
                    ser = serial.Serial(device, baudrate, timeout=timeout)
                    time.sleep(3)  # IMPORTANT: allow Arduino reset
                    ser.reset_input_buffer()
                    ser.write(b'R\n')
                    line = ser.readline().decode(errors="ignore").strip()
                    ser.close()

                    if line:
                        print(f"[INFO] Arduino detected on {device}")
                        return device
                except Exception:
                    pass

        return usb_ports[0]  # fallback






    def connect(self):
        if self.port is None:
            self.port = self.find_arduino_port(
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

    def collect_samples(self, samples=120, callback=None):
        self.flush() # <-- flush buffer before starting new measurement
        values_A, values_B, values_C = [], [], []

        count = 0
        print(f"[INFO] Starting new data collection. Target samples: {samples}")
        while count < samples:
            data_line = self.read_data()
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
