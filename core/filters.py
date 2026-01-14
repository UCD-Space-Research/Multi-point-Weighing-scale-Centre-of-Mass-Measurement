import numpy as np
from scipy.signal import firwin, lfilter

def moving_average(data, window_size=10):
    if len(data) < window_size:
        return np.array(data)  # not enough data to smooth
    return np.convolve(data, np.ones(window_size) / window_size, mode='valid')

def remove_outliers(data, threshold=2.5):
    data = np.array(data)
    mean = np.mean(data)
    std = np.std(data)
    if std == 0:
        return data  # prevent division by zero
    z_scores = (data - mean) / std
    return data[np.abs(z_scores) < threshold]


def lowpass_filter(data, sampling_freq, cutoff_freq, num_taps=101):
    """
    Applies a lowpass FIR filter to the input data.

    Parameters:
    - data (array-like): The data to be filtered.
    - sampling_freq (float): Sampling frequency in Hz.
    - cutoff_freq (float): Cutoff frequency in Hz.
    - num_taps (int): Number of filter coefficients (filter order + 1).

    Returns:
    - filtered_data (np.ndarray): The filtered data.
    """
    nyquist_freq = sampling_freq / 2.0
    normalized_cutoff = cutoff_freq / nyquist_freq

    # Design the filter using a Hamming window
    fir_coeff = firwin(num_taps, normalized_cutoff, window='hamming')

    # Apply the filter
    filtered_data = lfilter(fir_coeff, 1.0, data)

    return filtered_data