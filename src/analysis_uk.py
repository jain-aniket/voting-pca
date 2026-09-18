"""
Analysis of UK House of Commons voting records.
Evaluates dimensionality and multi-party structure in a Westminster parliament.
"""

import os
import sys
import json
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
import plotly.express as px
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

sys.path.insert(0, os.path.dirname(__file__))
from metrics import run_pca_evaluation

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
FIG_DIR = os.path.join(BASE_DIR, "output", "figures")
TAB_DIR = os.path.join(BASE_DIR, "output", "tables")

UK_PARTY_COLORS = {
    'Labour': '#E4003B',
    'Conservative': '#0087DC',
    'Liberal Democrat': '#FAA61A',
    'Scottish National Party': '#FDF38E',
    'Green Party': '#6AB023',
    'Reform UK': '#12B6CF',
    'Democratic Unionist Party': '#D46A4C',
    'Plaid Cymru': '#005B54',
    'Social Democratic & Labour Party': '#2AA82C',
    'Independent': '#708090'
}


def run_uk_analysis():
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(TAB_DIR, exist_ok=True)

    print("==================================================")
    print("STEP 3: UK House of Commons Multi-Party PCA")
    print("==================================================")

    raw_path = os.path.join(DATA_DIR, "uk_votes_raw.csv")
    mps_path = os.path.join(DATA_DIR, "uk_mps.csv")

    if not os.path.exists(raw_path) or not os.path.exists(mps_path):
        from fetch_data import fetch_uk_data
        fetch_uk_data()

    df = pd.read_csv(raw_path)
    mps = pd.read_csv(mps_path)

    print(f"Loaded {len(df):,} UK vote records across {df['roll_call'].nunique()} divisions.")

    pivot = df.pivot_table(
        index='person_id',
        columns='roll_call',
        values='is_yea',
        aggfunc='first',
        fill_value=0
    )
    print(f"UK vote pivot shape: {pivot.shape}")

    mp_info = mps.set_index('person_id')
    merged_mps = pivot.index.to_frame(index=False).set_index('person_id').join(mp_info)
    party_series = merged_mps['party'].fillna('Unknown')

    pca10 = PCA(n_components=10, random_state=42)
    Z = pca10.fit_transform(pivot)
    evr = pca10.explained_variance_ratio_

    print("\nUK Explained Variance Ratios:")
    for i in range(5):
        print(f"  PC{i+1}: {evr[i]*100:.2f}% (Cumulative: {np.cumsum(evr)[i]*100:.2f}%)")

    df_pca = pd.DataFrame(Z[:, :3], index=pivot.index, columns=['z1', 'z2', 'z3']).join(merged_mps)

    # Save clean dataset
    clean_path = os.path.join(DATA_DIR, "uk_votes_clean.csv")
    df_pca.to_csv(clean_path)

    # Multi-dimensional evaluation
    eval_df, _, _ = run_pca_evaluation(pivot, party_series, max_k=10, random_state=42)
    eval_df.to_csv(os.path.join(TAB_DIR, "uk_dimensions_metrics.csv"), index=False)

    # Interactive 2D Plot
    rng = np.random.default_rng(42)
    df_pca['z1_jit'] = df_pca['z1'] + rng.normal(0, 0.08, len(df_pca))
    df_pca['z2_jit'] = df_pca['z2'] + rng.normal(0, 0.08, len(df_pca))

    fig_2d = px.scatter(
        df_pca, x='z1_jit', y='z2_jit', color='party',
        title='UK House of Commons: 2D PCA Projection',
        width=850, height=600, opacity=0.75,
        color_discrete_map=UK_PARTY_COLORS,
        hover_data=['name', 'party'],
        labels={'z1_jit': f'PC1 ({evr[0]*100:.1f}%)', 'z2_jit': f'PC2 ({evr[1]*100:.1f}%)'}
    )
    fig_2d.update_layout(template="plotly_white")
    fig_2d.write_html(os.path.join(FIG_DIR, "uk_pca_2d.html"))

    # Matplotlib Static 2D Plot
    plt.figure(figsize=(9, 6), dpi=300)
    top_parties = party_series.value_counts().head(6).index
    for p in top_parties:
        sub = df_pca[df_pca['party'] == p]
        col = UK_PARTY_COLORS.get(p, '#808080')
        plt.scatter(sub['z1_jit'], sub['z2_jit'], c=col, label=f"{p} (n={len(sub)})", alpha=0.75, s=35, edgecolors='none')
    plt.title("UK House of Commons: 2D PCA Projection", fontsize=13, fontweight='bold', pad=12)
    plt.xlabel(f"Principal Component 1 ({evr[0]*100:.1f}%)", fontsize=11)
    plt.ylabel(f"Principal Component 2 ({evr[1]*100:.1f}%)", fontsize=11)
    plt.legend(frameon=True, loc='upper right')
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "uk_pca_2d.png"), dpi=300)
    plt.close()

    uk_summary = {
        "country": "United Kingdom",
        "legislature": "House of Commons",
        "num_members": int(pivot.shape[0]),
        "num_divisions": int(pivot.shape[1]),
        "pc1_explained_variance": float(evr[0]),
        "pc2_explained_variance": float(evr[1]),
        "pc3_explained_variance": float(evr[2]),
        "total_2d_explained_variance": float(evr[:2].sum()),
        "accuracy_k1": float(eval_df.loc[eval_df['k'] == 1, 'classification_accuracy'].values[0]),
        "accuracy_k2": float(eval_df.loc[eval_df['k'] == 2, 'classification_accuracy'].values[0]),
        "silhouette_k1": float(eval_df.loc[eval_df['k'] == 1, 'silhouette_score'].values[0]),
        "silhouette_k2": float(eval_df.loc[eval_df['k'] == 2, 'silhouette_score'].values[0])
    }
    with open(os.path.join(TAB_DIR, "uk_metrics.json"), "w") as f:
        json.dump(uk_summary, f, indent=2)

    print("UK analysis completed successfully.")
    return uk_summary, eval_df


if __name__ == "__main__":
    run_uk_analysis()
