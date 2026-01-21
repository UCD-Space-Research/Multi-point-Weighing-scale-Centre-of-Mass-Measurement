#this script generates some fake loadcell output for testing the report generation script


import numpy as np


def generate_dummy_loadcell_data(
    n_samples=200,
    base_signal=200_000,
    slope=0.2,
    noise_std=50,
    drift=0.01,
    seed=None):

    if seed is not None:
        np.random.seed(seed)

    x = np.arange(n_samples)

    signal = (
        base_signal
        + slope * x
        + drift * x
        + np.random.normal(0, noise_std, size=n_samples))

    return signal.tolist()

    
def generate_dummy_measurement():
    values_A = generate_dummy_loadcell_data(
        base_signal=200_000, slope=0.22, seed=7
    )
    values_B = generate_dummy_loadcell_data(
        base_signal=120_000, slope=0.23, seed=8
    )
    values_C = generate_dummy_loadcell_data(
        base_signal=195_000, slope=0.25, seed=9
    )

    return values_A, values_B, values_C


def main():
    Values_A, Values_B, Values_C = generate_dummy_measurement()
    print("----------- Values A -----------")
    print(Values_A)
    print("----------- Values B -----------")
    print(Values_B)
    print("----------- Values C -----------")
    print(Values_C)
    return 

if __name__ == "__main__":
    main()