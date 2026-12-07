import numpy as np
import matplotlib.pyplot as plt
from scipy.special import erfc
from itertools import product

# --- Simulation Parameters ---
NUM_BITS = 10**6
EbN0_dB_range = np.arange(0, 15, 1)

MODULATION_SCHEMES = ['BPSK', 'QPSK', '16-QAM']

rng = np.random.default_rng(42)  # Reproducible results


# --- 16-QAM Gray Coding Mapping ---
# Adjacent constellation levels differ by only one bit.
levels = {
    (0, 0): -3,
    (0, 1): -1,
    (1, 1): 1,
    (1, 0): 3
}

mapping = {
    bits: levels[bits[:2]] + 1j * levels[bits[2:]]
    for bits in product([0, 1], repeat=4)
}


# --- Main Simulation Function ---
def simulate_ber():

    ber_results = {scheme: [] for scheme in MODULATION_SCHEMES}
    theoretical_ber = {scheme: [] for scheme in MODULATION_SCHEMES}

    for EbN0_dB in EbN0_dB_range:

        print(f"Simulating for Eb/N0 = {EbN0_dB} dB")

        # Convert dB to linear scale
        EbN0_linear = 10**(EbN0_dB / 10.0)

        # Generate random bits
        transmitted_bits = rng.integers(0, 2, NUM_BITS)

        for scheme in MODULATION_SCHEMES:

            # --- Modulation ---

            if scheme == 'BPSK':

                k = 1

                # 0 -> +1, 1 -> -1
                transmitted_symbols = 1 - 2 * transmitted_bits

            elif scheme == 'QPSK':

                k = 2

                # Reshape bits into pairs
                # 00 -> (+1+j)/sqrt(2)
                # 01 -> (+1-j)/sqrt(2)
                # 10 -> (-1+j)/sqrt(2)
                # 11 -> (-1-j)/sqrt(2)

                transmitted_symbols = (
                    (1 - 2 * transmitted_bits[0::2])
                    + 1j * (1 - 2 * transmitted_bits[1::2])
                ) / np.sqrt(2)

            elif scheme == '16-QAM':

                k = 4

                bits_reshaped = transmitted_bits.reshape(-1, k)

                transmitted_symbols = np.array([
                    mapping[tuple(b)] for b in bits_reshaped
                ])

                # Normalize average symbol energy
                transmitted_symbols /= np.sqrt(10)

            # --- AWGN Channel ---

            # Es/N0 = k * Eb/N0
            EsN0_linear = k * EbN0_linear

            # Noise variance per dimension
            noise_variance = 1 / (2 * EsN0_linear)

            noise = np.sqrt(noise_variance) * (
                rng.standard_normal(len(transmitted_symbols))
                + 1j * rng.standard_normal(len(transmitted_symbols))
            )

            received_symbols = transmitted_symbols + noise

            # --- Demodulation ---

            if scheme == 'BPSK':

                received_bits = (
                    np.real(received_symbols) < 0
                ).astype(int)

            elif scheme == 'QPSK':

                bits_real = (
                    np.real(received_symbols) < 0
                ).astype(int)

                bits_imag = (
                    np.imag(received_symbols) < 0
                ).astype(int)

                received_bits = np.empty(NUM_BITS, dtype=int)

                received_bits[0::2] = bits_real
                received_bits[1::2] = bits_imag

            elif scheme == '16-QAM':

                constellation = (
                    np.array(list(mapping.values())) / np.sqrt(10)
                )

                bit_mapping = np.array(list(mapping.keys()))

                # Calculate distances from received symbols
                # to all 16 constellation points

                distances = np.abs(
                    received_symbols[:, np.newaxis]
                    - constellation[np.newaxis, :]
                )

                # Find nearest constellation point
                closest_indices = np.argmin(distances, axis=1)

                # Recover transmitted bits
                received_bits = bit_mapping[closest_indices].flatten()

            # --- BER Calculation ---

            num_errors = np.sum(transmitted_bits != received_bits)

            ber = num_errors / NUM_BITS

            ber_results[scheme].append(ber)

        # --- Theoretical BER ---

        theoretical_ber['BPSK'].append(
            0.5 * erfc(np.sqrt(EbN0_linear))
        )

        theoretical_ber['QPSK'].append(
            0.5 * erfc(np.sqrt(EbN0_linear))
        )

        theoretical_ber['16-QAM'].append(
            (3 / 8) * erfc(np.sqrt(0.4 * EbN0_linear))
        )

    return ber_results, theoretical_ber


# --- Plotting Function ---
def plot_results(sim_ber, theory_ber):

    plt.figure(figsize=(10, 7))

    for scheme in MODULATION_SCHEMES:

        plt.semilogy(
            EbN0_dB_range,
            sim_ber[scheme],
            'o',
            label=f'Simulated {scheme}'
        )

        plt.semilogy(
            EbN0_dB_range,
            theory_ber[scheme],
            '-',
            label=f'Theoretical {scheme}'
        )

    plt.grid(True, which='both')

    plt.xlabel(r'$E_b/N_0$ (dB)')
    plt.ylabel('Bit Error Rate (BER)')

    plt.title(
        'BER Performance of Digital Modulation Schemes in AWGN Channel'
    )

    plt.legend()
    plt.ylim([10**-5, 1])
    plt.show()


# --- Main Execution ---
if __name__ == '__main__':

    simulated_ber_results, theoretical_ber_results = simulate_ber()

    plot_results(simulated_ber_results, theoretical_ber_results)
