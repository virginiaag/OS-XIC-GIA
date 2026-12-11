import argparse
import os

import numpy as np
import pandas as pd

# =====================================================================
# 1. INPUT FILE PATH AND CONFIGURATION
# =====================================================================
parser = argparse.ArgumentParser(
    description="Run a SAM-style differential analysis (3 vs 3 replicates) on a tab-delimited intensity matrix."
)
parser.add_argument(
    "-i", "--input",
    required=True,
    help="Path to the tab-delimited input file (e.g. XIC_ForSAM.txt). The first column must contain "
         "protein identifiers, followed by at least 6 numeric intensity columns (3 vs 3)."
)
args = parser.parse_args()

input_path = args.input
output_dir = os.path.dirname(os.path.abspath(input_path))

print("📖 Loading PXD000279 data file (.txt)...")
try:
    # index_col=0 sets the first column (protein identifiers) as the index
    df_raw = pd.read_csv(input_path, index_col=0, sep='\t')
except FileNotFoundError:
    raise FileNotFoundError(f"❌ File not found at the specified path: {input_path}. Please check the location.")

# Keep only numeric columns (ensures the 6 intensity columns)
df_numeric = df_raw.select_dtypes(include=[np.number])

# Validate that we have the 6 data columns corresponding to the samples
if df_numeric.shape[1] < 6:
    raise ValueError(f"❌ The file must contain at least 6 intensity columns (3 vs 3). Found: {df_numeric.shape[1]}")

# =====================================================================
# 2. GROUP DEFINITION (3 replicates per condition)
# =====================================================================
# Strictly take the first 6 columns (Python indices 0 to 5)
# Group A: First 3 columns (Treated / E.coli 1)
# Group B: Next 3 columns (Control / E.coli 3)
group_A = df_numeric.iloc[:, 0:3]
group_B = df_numeric.iloc[:, 3:6]

print(f"\n📊 Detected experimental design configuration (PXD000279):")
print(f"   • Group A samples (3 replicates): {list(group_A.columns)}")
print(f"   • Group B samples (3 replicates): {list(group_B.columns)}")

# Merge the samples into a clean matrix
df_data = pd.concat([group_A, group_B], axis=1)

# Imputation of missing values if NaNs exist (required for SAM permutations)
if df_data.isna().sum().sum() > 0:
    print("🔧 Missing values detected (NaN). Imputing with the protein median...")
    df_data = df_data.apply(lambda row: row.fillna(row.median()), axis=1)
    df_data = df_data.dropna()  # Remove rows that remained completely empty

# Redefine the clean matrices after imputation as pure numeric arrays
X_A = df_data.iloc[:, 0:3].values
X_B = df_data.iloc[:, 3:6].values
X_contrast = np.hstack((X_A, X_B))

# =====================================================================
# 3. SAM ALGORITHM ADAPTED FOR 3 VS 3 DESIGN
# =====================================================================
print(f"\n🚀 Running plain SAM algorithm (3 replicates vs 3 replicates)...")

n_rep = 3  # 3 replicates per condition
labels = np.array([1, 1, 1, 0, 0, 0])  # Balanced 3 vs 3 design

# Note: With 3 vs 3 the total number of unique possible permutations is 20.
# We fix 100 permutations using the standard random resampling of the algorithm.
n_permutations = 100
np.random.seed(42)  # Fixed seed for reproducibility

df_final_results = pd.DataFrame(index=df_data.index)

# Means and standard deviations per group
mean_A = X_A.mean(axis=1)
mean_B = X_B.mean(axis=1)

std_A = X_A.std(axis=1, ddof=1)
std_B = X_B.std(axis=1, ddof=1)

# Pooled standard deviation (for 3 vs 3)
s_pooled = np.sqrt(((n_rep - 1) * std_A**2 + (n_rep - 1) * std_B**2) / (n_rep + n_rep - 2))

# Fudge factor s0 (50th percentile to stabilize low variances)
s0 = np.percentile(s_pooled, 50)

# Observed SAM d statistic
d_observed = (mean_A - mean_B) / (s_pooled + s0)

# --- Permutation process to estimate the null distribution ---
d_perm_matrix = np.zeros((X_contrast.shape[0], n_permutations))

for p in range(n_permutations):
    labels_perm = np.random.permutation(labels)
    idx_A = np.where(labels_perm == 1)[0]
    idx_B = np.where(labels_perm == 0)[0]

    m_A = X_contrast[:, idx_A].mean(axis=1)
    m_B = X_contrast[:, idx_B].mean(axis=1)
    s_A = X_contrast[:, idx_A].std(axis=1, ddof=1)
    s_B = X_contrast[:, idx_B].std(axis=1, ddof=1)

    sp = np.sqrt(((n_rep - 1) * s_A**2 + (n_rep - 1) * s_B**2) / (n_rep + n_rep - 2))
    d_perm_matrix[:, p] = (m_A - m_B) / (sp + s0)

# Sort each permutation individually to build the expected d-score
d_perm_sorted = np.sort(d_perm_matrix, axis=0)
d_expected = d_perm_sorted.mean(axis=1)

# Compute the absolute empirical distances from the null hypothesis
score_distance = np.abs(d_observed - d_expected)

# Assign results to the master dataframe
df_final_results['SAM_d_Score'] = d_observed
df_final_results['Expected_Score'] = d_expected
df_final_results['Score_Distance'] = score_distance
df_final_results['Log2_Fold_Change'] = mean_A - mean_B

# =====================================================================
# 4. CONSOLIDATION AND EXPORT OF RESULTS
# =====================================================================
output_file = os.path.join(output_dir, "resultados_xic_SAM.csv")
df_final_results.to_csv(output_file)

print(f"\n✨ Statistical analysis completed successfully!")
print(f"💾 File exported for Excel: '{output_file}'")
print(f"📊 Final dimensions of the exported matrix: {df_final_results.shape}")
