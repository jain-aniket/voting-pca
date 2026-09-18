"""
Analysis of Canadian House of Commons voting records (44th Parliament, 1st Session).
Performs PCA, multi-dimensional evaluation, party differentiation analysis,
and generates interactive and publication-quality visualizations.
"""

import os
import sys
import json
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
import plotly.express as px
import plotly.graph_objects as go
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

# Ensure local imports work
sys.path.insert(0, os.path.dirname(__file__))
from metrics import run_pca_evaluation

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
FIG_DIR = os.path.join(BASE_DIR, "output", "figures")
TAB_DIR = os.path.join(BASE_DIR, "output", "tables")

# Standard Canadian political party colors
CAN_PARTY_COLORS = {
    'Liberal': '#D71920',          # Official Liberal Red
    'Conservative': '#1A4782',     # Official Conservative Blue
    'Bloc Québécois': '#00A7EC',   # Official Bloc Sky Blue
    'NDP': '#F58220',              # Official NDP Orange
    'Green Party': '#3D9B35',      # Official Green
    'Independent': '#808080'       # Neutral Gray
}


def run_canada_analysis():
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(TAB_DIR, exist_ok=True)

    print("==================================================")
    print("STEP 2: Canadian House of Commons Multi-Party PCA")
    print("==================================================")

    raw_path = os.path.join(DATA_DIR, "canada_votes_raw.csv")
    mps_path = os.path.join(DATA_DIR, "canada_mps.csv")

    if not os.path.exists(raw_path) or not os.path.exists(mps_path):
        from fetch_data import fetch_canada_data
        fetch_canada_data()

    df = pd.read_csv(raw_path)
    mps = pd.read_csv(mps_path)

    print(f"Loaded {len(df):,} vote participation records across {df['roll_call'].nunique()} votes.")
    print(f"Total unique MPs: {df['person_id'].nunique()}")

    # 1. Pivot Table: MPs x Roll Calls (1 for Yea, 0 otherwise)
    pivot = df.pivot_table(
        index='person_id',
        columns='roll_call',
        values='is_yea',
        aggfunc='first',
        fill_value=0
    )
    print(f"Canada vote pivot shape: {pivot.shape}")

    # Map MP metadata
    mp_info = mps.set_index('person_id')
    merged_mps = pivot.index.to_frame(index=False).set_index('person_id').join(mp_info)

    party_series = merged_mps['party'].fillna('Unknown')
    print("\nParty distribution in pivoted matrix:")
    print(party_series.value_counts())

    # Matrix rank
    X = pivot.to_numpy()
    rank = int(np.linalg.matrix_rank(X - X.mean(axis=0)))
    print(f"Matrix rank of centered data: {rank} (out of max {min(pivot.shape)})")

    # 2. Fit PCA (10 components)
    pca10 = PCA(n_components=10, random_state=42)
    Z = pca10.fit_transform(pivot)
    evr = pca10.explained_variance_ratio_

    print("\nExplained Variance Ratios:")
    for i in range(5):
        print(f"  PC{i+1}: {evr[i]*100:.2f}% (Cumulative: {np.cumsum(evr)[i]*100:.2f}%)")

    # Assemble 2D and 3D dataframes
    df_pca = pd.DataFrame(Z[:, :3], index=pivot.index, columns=['z1', 'z2', 'z3'])
    df_pca = df_pca.join(merged_mps)

    # Save clean dataset
    clean_path = os.path.join(DATA_DIR, "canada_votes_clean.csv")
    df_pca.to_csv(clean_path)
    print(f"Saved clean pivoted Canada dataset to {clean_path}")

    # Add jitter for visualization
    rng = np.random.default_rng(42)
    df_pca['z1_jittered'] = df_pca['z1'] + rng.normal(0, 0.08, len(df_pca))
    df_pca['z2_jittered'] = df_pca['z2'] + rng.normal(0, 0.08, len(df_pca))

    # 3. Interactive Visualizations
    # Figure 1: 2D PCA Scatter
    fig_2d = px.scatter(
        df_pca, x='z1_jittered', y='z2_jittered', color='party',
        title='Canadian House of Commons: 2D PCA Projection (44th Parliament)',
        width=850, height=600, opacity=0.8,
        color_discrete_map=CAN_PARTY_COLORS,
        hover_data=['name', 'party', 'province', 'constituency'],
        labels={
            'z1_jittered': f'PC1 ({evr[0]*100:.1f}% var) — Government (Liberal/NDP) vs Opposition',
            'z2_jittered': f'PC2 ({evr[1]*100:.1f}% var) — Bloc Québécois Regionalism Axis'
        }
    )
    fig_2d.update_layout(template="plotly_white", font=dict(family="sans-serif", size=12))
    fig_2d.write_html(os.path.join(FIG_DIR, "canada_pca_2d.html"))

    # Figure 2: 3D PCA Scatter
    fig_3d = px.scatter_3d(
        df_pca, x='z1', y='z2', z='z3', color='party',
        title='Canadian Parliament: 3D PCA Space (Resolving Multi-Party Structure)',
        width=900, height=700, opacity=0.85,
        color_discrete_map=CAN_PARTY_COLORS,
        hover_data=['name', 'party', 'province', 'constituency'],
        labels={
            'z1': f'PC1 ({evr[0]*100:.1f}%)',
            'z2': f'PC2 ({evr[1]*100:.1f}%)',
            'z3': f'PC3 ({evr[2]*100:.1f}%)'
        }
    )
    fig_3d.update_traces(marker=dict(size=4))
    fig_3d.write_html(os.path.join(FIG_DIR, "canada_pca_3d.html"))

    # Figure 3: Scree Plot
    scree_df = pd.DataFrame({
        'component': list(range(1, 11)),
        'explained_variance': evr,
        'cumulative_variance': np.cumsum(evr)
    })
    fig_scree = px.line(
        scree_df, x='component', y='explained_variance', markers=True,
        title='Canadian Parliament: Scree Plot (Explained Variance by Component)',
        width=750, height=480,
        labels={'component': 'Principal Component #', 'explained_variance': 'Fraction of Total Variance'}
    )
    fig_scree.update_layout(template="plotly_white")
    fig_scree.write_html(os.path.join(FIG_DIR, "canada_scree_plot.html"))

    # Figure 4: PC1 & PC2 Loadings
    w1 = pca10.components_[0]
    w2 = pca10.components_[1]
    loadings_df = pd.DataFrame({
        'roll_call': pivot.columns,
        'PC1_Weight': w1,
        'PC2_Weight': w2
    })
    fig_loadings = px.bar(
        loadings_df, x='roll_call', y=['PC1_Weight', 'PC2_Weight'],
        barmode='group',
        title='Canadian Parliament: Feature Weights (Loadings) in PC1 and PC2',
        width=1000, height=480,
        labels={'roll_call': 'Roll Call Vote Number', 'value': 'Component Loading Weight', 'variable': 'Component'}
    )
    fig_loadings.update_layout(template="plotly_white")
    fig_loadings.write_html(os.path.join(FIG_DIR, "canada_loadings.html"))

    # 4. Multi-Dimensional Evaluation (k = 1 to 10)
    print("\nRunning multi-dimensional evaluation (k = 1 to 10)...")
    eval_df, _, _ = run_pca_evaluation(pivot, party_series, max_k=10, random_state=42)
    print(eval_df[['k', 'explained_variance', 'cumulative_variance', 'classification_accuracy', 'silhouette_score']].to_string(index=False))

    # Save metrics table
    eval_df.to_csv(os.path.join(TAB_DIR, "canada_dimensions_metrics.csv"), index=False)

    # Figure 5: Metrics vs Dimensions
    fig_dims = px.line(
        eval_df, x='k', y=['cumulative_variance', 'classification_accuracy', 'silhouette_score'],
        markers=True,
        title='Canadian Parliament: Metrics vs Number of Dimensions (k)',
        labels={'k': 'Number of Dimensions (k)', 'value': 'Metric Score', 'variable': 'Metric'},
        width=800, height=500
    )
    fig_dims.update_layout(template="plotly_white")
    fig_dims.write_html(os.path.join(FIG_DIR, "canada_metrics_vs_dimensions.html"))

    # 5. Party Confusion Matrix Across Dimensions
    major_parties = ['Liberal', 'Conservative', 'Bloc Québécois', 'NDP']
    major_mask = party_series.isin(major_parties)
    Z_maj = Z[major_mask]
    y_maj = party_series[major_mask].values

    confusion_results = {}
    for k in [1, 2, 3]:
        clf = LogisticRegression(max_iter=1000, random_state=42).fit(Z_maj[:, :k], y_maj)
        preds = clf.predict(Z_maj[:, :k])
        rep = classification_report(y_maj, preds, output_dict=True, zero_division=0)
        cm = confusion_matrix(y_maj, preds, labels=major_parties)
        confusion_results[f"k_{k}"] = {
            "report": rep,
            "confusion_matrix": cm.tolist()
        }
        print(f"\n--- Canadian Party Classification at k={k} ---")
        print(pd.DataFrame(rep).transpose().to_string())

    with open(os.path.join(TAB_DIR, "canada_confusion_by_k.json"), "w") as f:
        json.dump(confusion_results, f, indent=2)

    # 6. High-Res Matplotlib Static Figures
    # Plot 1 (Matplotlib): 2D PCA Scatter
    plt.figure(figsize=(9, 6), dpi=300)
    for p in ['Liberal', 'Conservative', 'Bloc Québécois', 'NDP', 'Green Party', 'Independent']:
        sub = df_pca[df_pca['party'] == p]
        if len(sub) > 0:
            col = CAN_PARTY_COLORS.get(p, '#808080')
            plt.scatter(sub['z1_jittered'], sub['z2_jittered'], c=col, label=f"{p} (n={len(sub)})", alpha=0.75, s=45, edgecolors='none')
    plt.axvline(0, color='gray', linestyle='--', alpha=0.4)
    plt.axhline(0, color='gray', linestyle='--', alpha=0.4)
    plt.title("Canadian House of Commons: 2D PCA Projection (44th Parliament)", fontsize=13, fontweight='bold', pad=12)
    plt.xlabel(f"Principal Component 1 ({evr[0]*100:.1f}% var) — Government vs Opposition", fontsize=11)
    plt.ylabel(f"Principal Component 2 ({evr[1]*100:.1f}% var) — Bloc Québécois Sovereignty Axis", fontsize=11)
    plt.legend(frameon=True, loc='upper left', bbox_to_anchor=(1.02, 1), borderaxespad=0.)
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "canada_pca_2d.png"), dpi=300)
    plt.close()

    # Plot 2 (Matplotlib): Scree & Cumulative Variance
    fig, ax1 = plt.subplots(figsize=(8, 5), dpi=300)
    ax2 = ax1.twinx()
    ax1.bar(eval_df['k'], eval_df['explained_variance'], color='#e06666', alpha=0.7, label='Individual Explained Var')
    ax2.plot(eval_df['k'], eval_df['cumulative_variance'], color='#2b5b84', marker='o', linewidth=2, label='Cumulative Explained Var')
    ax1.set_xlabel("Number of Principal Components (k)", fontsize=11)
    ax1.set_ylabel("Individual Explained Variance", color='#e06666', fontsize=11)
    ax2.set_ylabel("Cumulative Explained Variance", color='#2b5b84', fontsize=11)
    ax1.set_title("Canada: Explained Variance by Component (Scree Plot)", fontsize=13, fontweight='bold', pad=12)
    ax1.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    ax1.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "canada_scree_plot.png"), dpi=300)
    plt.close()

    # Summary JSON
    canada_summary = {
        "country": "Canada",
        "legislature": "House of Commons",
        "session": "44th Parliament, 1st Session (Votes 100-159, Spring 2022)",
        "num_members": int(pivot.shape[0]),
        "num_roll_calls": int(pivot.shape[1]),
        "matrix_rank": rank,
        "pc1_explained_variance": float(evr[0]),
        "pc2_explained_variance": float(evr[1]),
        "pc3_explained_variance": float(evr[2]),
        "pc4_explained_variance": float(evr[3]),
        "total_2d_explained_variance": float(evr[:2].sum()),
        "total_3d_explained_variance": float(evr[:3].sum()),
        "party_counts": party_series.value_counts().to_dict(),
        "dimensions_for_90pct_variance": int(eval_df[eval_df['cumulative_variance'] >= 0.90]['k'].min() if (eval_df['cumulative_variance'] >= 0.90).any() else -1),
        "accuracy_k1": float(eval_df.loc[eval_df['k'] == 1, 'classification_accuracy'].values[0]),
        "accuracy_k2": float(eval_df.loc[eval_df['k'] == 2, 'classification_accuracy'].values[0]),
        "accuracy_k3": float(eval_df.loc[eval_df['k'] == 3, 'classification_accuracy'].values[0]),
        "accuracy_k4": float(eval_df.loc[eval_df['k'] == 4, 'classification_accuracy'].values[0]),
        "ndp_recall_k1": float(confusion_results["k_1"]["report"]["NDP"]["recall"]),
        "ndp_recall_k2": float(confusion_results["k_2"]["report"]["NDP"]["recall"]),
        "silhouette_k1": float(eval_df.loc[eval_df['k'] == 1, 'silhouette_score'].values[0]),
        "silhouette_k2": float(eval_df.loc[eval_df['k'] == 2, 'silhouette_score'].values[0]),
        "silhouette_k4": float(eval_df.loc[eval_df['k'] == 4, 'silhouette_score'].values[0])
    }
    with open(os.path.join(TAB_DIR, "canada_metrics.json"), "w") as f:
        json.dump(canada_summary, f, indent=2)

    print("\nCanadian Parliamentary analysis completed successfully.")
    return canada_summary, eval_df, df_pca


if __name__ == "__main__":
    run_canada_analysis()
