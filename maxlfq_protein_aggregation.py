import argparse
import os
import sys

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def solve_maxlfq(ion_matrix_protein):
    """
    Corrected version of the MaxLFQ algorithm (Cox et al., 2014), optimized for NaNs.
    """
    num_samples = ion_matrix_protein.shape[1]

    # 1. Compute the distance matrix (medians of paired log2 ratios)
    A = np.zeros((num_samples, num_samples))
    W = np.zeros((num_samples, num_samples))

    for i in range(num_samples):
        for j in range(num_samples):
            if i != j:
                ratios = ion_matrix_protein.iloc[:, i] - ion_matrix_protein.iloc[:, j]
                valid_ratios = ratios.dropna()

                if len(valid_ratios) >= 2:
                    A[i, j] = np.median(valid_ratios)
                    W[i, j] = 1  # Valid weight

    # 2. Set up the least-squares system
    def objective_function(x):
        residuals = 0
        for i in range(num_samples):
            for j in range(num_samples):
                if W[i, j] == 1:
                    residuals += (x[i] - x[j] - A[i, j]) ** 2
        return residuals

    # CRITICAL FIX: identify which samples have at least some valid data
    samples_with_data = ion_matrix_protein.notna().any(axis=0).values
    if not any(samples_with_data):
        return [np.nan] * num_samples

    # The anchor is computed only by averaging the samples that were actually measured
    total_log2_mean = np.nanmean(ion_matrix_protein.values)

    # The constraint only acts on the positions that have real data
    constraint = {
        'type': 'eq',
        'fun': lambda x: np.mean([x[k] for k in range(num_samples) if samples_with_data[k]]) - total_log2_mean
    }

    # Smart initial estimate
    x0 = ion_matrix_protein.mean(axis=0).fillna(total_log2_mean).values

    res = minimize(objective_function, x0, constraints=constraint, method='SLSQP')

    if res.success:
        solution = res.x
        # If a sample had no ion data at all (entirely NaN), return it as NaN instead of inventing a value
        for k in range(num_samples):
            if not samples_with_data[k]:
                solution[k] = np.nan
        return solution
    else:
        return [np.nan] * num_samples


def parse_args():
    parser = argparse.ArgumentParser(
        description="Aggregate ion-level intensities into protein-level quantities using MaxLFQ."
    )
    parser.add_argument(
        "-i", "--input",
        required=True,
        help="Path to the input tab-delimited wide-matrix file (e.g. report.aq_reformat). "
             "Must contain 'protein' and 'ion' columns plus one column per sample."
    )
    parser.add_argument(
        "-o", "--output",
        required=True,
        help="Path to the output tab-delimited file with MaxLFQ protein intensities."
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    input_file = args.input
    output_file = args.output

    print(f"[*] Loading wide-matrix file: {input_file}")
    if not os.path.exists(input_file):
        print("[ERROR] File not found.")
        sys.exit(1)

    # Read the tab-delimited file
    df = pd.read_csv(input_file, sep="\t")

    # Names of the control columns
    col_protein = 'protein'
    col_ion = 'ion'

    # Automatically identify the sample columns (all columns except protein and ion)
    sample_columns = [c for c in df.columns if c not in [col_protein, col_ion]]
    print(f"[*] Samples detected: {sample_columns}")

    print("[*] Transforming intensity data to log2 scale...")
    # Convert to numeric for safety, replace 0 with NaN and apply log2
    for col in sample_columns:
        df[col] = pd.to_numeric(df[col], errors='coerce')
        df[col] = np.log2(df[col].replace(0, np.nan))

    print("[*] Grouping and computing MaxLFQ per protein...")
    protein_results = {}

    # Group by protein
    grouped = df.groupby(col_protein)
    total = len(grouped)

    for idx, (prot, sub_df) in enumerate(grouped):
        # Extract the ion intensity matrix for this protein
        prot_matrix = sub_df[sample_columns]

        # Safety filter: at least 2 ions are required to compute MaxLFQ
        if prot_matrix.shape[0] >= 2:
            log2_intensities = solve_maxlfq(prot_matrix)
            # Convert back to linear scale (2^x) for the final output
            protein_results[prot] = [2 ** val if not np.isnan(val) else 0 for val in log2_intensities]
        else:
            # Discard potential false positives based on a single unstable ion
            protein_results[prot] = [0] * len(sample_columns)

        if idx % 500 == 0:
            print(f"    Processed {idx}/{total} proteins...")

    # Save results in a clean format
    df_out = pd.DataFrame.from_dict(protein_results, orient='index', columns=sample_columns)
    df_out.index.name = 'protein'
    df_out.to_csv(output_file, sep="\t")
    print(f"[+] Completed successfully! Output file saved to: {output_file}")
