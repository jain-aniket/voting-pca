"""
Replication and extended dimensionality analysis of US Congressional voting records
(House of Representatives, 116th Congress, 1st session, September 2019).
Replicates the exact figures, matrix rank, explained variance, and party separation from example.html.
"""

import os
import json
from datetime import datetime
import numpy as np
import pandas as pd
import yaml
from sklearn.decomposition import PCA
import plotly.express as px
import plotly.io as pio
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

from metrics import run_pca_evaluation

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
FIG_DIR = os.path.join(BASE_DIR, "output", "figures")
TAB_DIR = os.path.join(BASE_DIR, "output", "tables")


def run_us_analysis():
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(TAB_DIR, exist_ok=True)

    print("==================================================")
    print("STEP 1: Replicating US Congressional Records PCA")
    print("==================================================")

    # 1. Load votes
    votes_path = os.path.join(DATA_DIR, "votes.csv")
    if not os.path.exists(votes_path):
        from fetch_data import fetch_us_data
        fetch_us_data()

    votes = pd.read_csv(votes_path).astype({"roll call": str})
    print(f"Raw votes shape: {votes.shape}")
    print("Vote distribution:")
    print(votes['vote'].value_counts())

    # 2. Pivot table: 1 for Yes, 0 otherwise
    def was_yes(s):
        return 1 if s.iloc[0] == "Yes" else 0

    vote_pivot = votes.pivot_table(
        index='member',
        columns='roll call',
        values='vote',
        aggfunc=was_yes,
        fill_value=0
    )
    print(f"\nVote pivot shape: {vote_pivot.shape} (Expected: 441 x 41)")
    assert vote_pivot.shape == (441, 41), f"Unexpected pivot shape: {vote_pivot.shape}"

    # Check matrix rank
    X = vote_pivot.to_numpy()
    rank = int(np.linalg.matrix_rank(X - X.mean(axis=0)))
    print(f"Matrix rank of centered data: {rank} (Expected: 41 - Full Rank)")

    # 3. PCA in three lines
    model = PCA(n_components=2, random_state=42)
    Z = model.fit_transform(vote_pivot)
    evr = model.explained_variance_ratio_
    print(f"PCA 2D explained variance ratio: [PC1: {evr[0]:.6f}, PC2: {evr[1]:.6f}]")
    print(f"Total 2-component explained variance: {evr.sum():.6f}")

    # 4. Join legislator roster
    yaml_path = os.path.join(DATA_DIR, "legislators-2019.yaml")
    with open(yaml_path, "r") as f:
        legislators_data = yaml.safe_load(f)

    def to_date(s):
        return datetime.strptime(s, "%Y-%m-%d")

    legs = pd.DataFrame(
        columns=['leg_id', 'first', 'last', 'state', 'chamber', 'party', 'birthday'],
        data=[[
            x['id']['bioguide'],
            x['name']['first'],
            x['name']['last'],
            x['terms'][-1]['state'],
            x['terms'][-1]['type'],
            x['terms'][-1]['party'],
            to_date(x['bio']['birthday'])
        ] for x in legislators_data]
    )
    legs['age'] = 2024 - legs['birthday'].dt.year

    vote_2d = pd.DataFrame(Z, index=vote_pivot.index, columns=['z1', 'z2'])
    vote_2d = vote_2d.join(legs.set_index('leg_id'))

    # Save clean dataset
    clean_path = os.path.join(DATA_DIR, "us_votes_clean.csv")
    vote_2d.to_csv(clean_path)
    print(f"Saved merged dataset to {clean_path}")

    # 5. Sign-of-z1 party recovery metric
    labeled = vote_2d.dropna(subset=['party'])
    guess = np.where(labeled['z1'] > 0, 'Democrat', 'Republican')
    sign_accuracy = float((guess == labeled['party']).mean())
    print(f"\nParty recovery with sign of z1 alone: {sign_accuracy * 100:.2f}% (Expected: ~97.95%)")

    # Add jitter and age for pretty plotting
    rng = np.random.default_rng(42)
    vote_2d['z1_jittered'] = vote_2d['z1'] + rng.normal(0, 0.1, len(vote_2d))
    vote_2d['z2_jittered'] = vote_2d['z2'] + rng.normal(0, 0.1, len(vote_2d))

    # 6. Generate Replicated Visualizations
    color_map = {'Democrat': '#1f77b4', 'Republican': '#d62728', 'Independent': '#2ca02c'}

    # Plot 1: 2D PCA Scatter (Unjittered)
    fig_2d = px.scatter(
        vote_2d, x='z1', y='z2', color='party',
        title='US Congressional Votes: 2D PCA Projection (Partisan Clustering)',
        width=850, height=600, opacity=0.75,
        color_discrete_map=color_map,
        hover_data=['first', 'last', 'state'],
        labels={'z1': 'First Principal Component (z1)', 'z2': 'Second Principal Component (z2)'}
    )
    fig_2d.update_layout(template="plotly_white", font=dict(family="sans-serif", size=12))
    fig_2d.write_html(os.path.join(FIG_DIR, "us_pca_2d.html"), include_plotlyjs='cdn')

    # Plot 2: Jittered 2D PCA Scatter with Age
    fig_jitter = px.scatter(
        vote_2d, x='z1_jittered', y='z2_jittered', color='party', size='age',
        title='US Congressional Votes: 2D PCA with Jitter and Legislator Age',
        width=850, height=600, opacity=0.75, size_max=10,
        color_discrete_map=color_map,
        hover_data=['first', 'last', 'state', 'party'],
        labels={'z1_jittered': 'First Principal Component (z1, jittered)', 'z2_jittered': 'Second Principal Component (z2, jittered)'}
    )
    fig_jitter.update_layout(template="plotly_white", font=dict(family="sans-serif", size=12))
    fig_jitter.write_html(os.path.join(FIG_DIR, "us_pca_jittered.html"), include_plotlyjs='cdn')

    # Plot 3: 10-component Scree Plot
    model10 = PCA(n_components=10, random_state=42).fit(vote_pivot)
    scree_df = pd.DataFrame({
        'component': list(range(1, 11)),
        'explained_variance': model10.explained_variance_ratio_,
        'cumulative_variance': np.cumsum(model10.explained_variance_ratio_)
    })

    fig_scree = px.line(
        scree_df, x='component', y='explained_variance', markers=True,
        title='US Congressional Votes: Scree Plot (Explained Variance by Component)',
        width=750, height=480,
        labels={'component': 'Principal Component #', 'explained_variance': 'Fraction of Total Variance'}
    )
    fig_scree.update_layout(template="plotly_white")
    fig_scree.write_html(os.path.join(FIG_DIR, "us_scree_plot.html"), include_plotlyjs='cdn')

    # Plot 4: PC1 Loadings Bar Chart
    w1 = model.components_[0]
    loadings_df = pd.DataFrame({'roll_call': vote_pivot.columns, 'weight': w1})
    fig_loadings = px.bar(
        loadings_df, x='roll_call', y='weight',
        title='US Congressional Votes: Weights (Loadings) in First Principal Component',
        width=950, height=450,
        labels={'roll_call': 'Roll Call Vote Number', 'weight': 'Weight in PC1'}
    )
    fig_loadings.update_layout(template="plotly_white")
    fig_loadings.write_html(os.path.join(FIG_DIR, "us_pc1_loadings.html"), include_plotlyjs='cdn')

    # Plot 5: Centered Party Yes Rates by Roll Call
    vote_pivot_centered = vote_pivot - vote_pivot.mean()
    party_yes_dev = vote_pivot_centered.join(labeled['party']).groupby('party').mean()
    party_yes_dev_long = party_yes_dev.reset_index().melt(
        id_vars='party', var_name='roll call', value_name='Yes Rate Centered'
    )
    fig_dev = px.bar(
        party_yes_dev_long, x='roll call', y='Yes Rate Centered',
        facet_row='party', color='party', color_discrete_map=color_map,
        title='US Congressional Votes: Party Yes Rate Relative to House Average',
        width=950, height=800
    )
    fig_dev.for_each_annotation(lambda a: a.update(text=a.text.split('=')[-1]))
    fig_dev.update_layout(showlegend=False, template="plotly_white")
    fig_dev.write_html(os.path.join(FIG_DIR, "us_party_deviation.html"), include_plotlyjs='cdn')

    # 7. Extended Dimensionality Analysis (k = 1 to 10)
    print("\nRunning multi-dimensional evaluation (k = 1 to 10)...")
    eval_df, pca_full, Z_full = run_pca_evaluation(vote_pivot, vote_2d['party'], max_k=10, random_state=42)
    print(eval_df[['k', 'explained_variance', 'cumulative_variance', 'classification_accuracy', 'silhouette_score']].to_string(index=False))

    # Save metrics table
    eval_df.to_csv(os.path.join(TAB_DIR, "us_dimensions_metrics.csv"), index=False)

    # Plot 6: Combined Accuracy & Variance vs Dimensions
    fig_dims = px.line(
        eval_df, x='k', y=['cumulative_variance', 'classification_accuracy', 'silhouette_score'],
        markers=True,
        title='US Congress: Metrics vs Number of Dimensions (k)',
        labels={'k': 'Number of Dimensions (k)', 'value': 'Metric Score', 'variable': 'Metric'},
        width=800, height=500
    )
    fig_dims.update_layout(template="plotly_white")
    fig_dims.write_html(os.path.join(FIG_DIR, "us_metrics_vs_dimensions.html"), include_plotlyjs='cdn')

    # 8. Matplotlib High-Res Static Exports
    # Plot 1 (Matplotlib): 2D Scatter
    plt.figure(figsize=(9, 6), dpi=300)
    for p, col in [('Democrat', '#1f77b4'), ('Republican', '#d62728'), ('Independent', '#2ca02c')]:
        sub = vote_2d[vote_2d['party'] == p]
        plt.scatter(sub['z1_jittered'], sub['z2_jittered'], c=col, label=p, alpha=0.7, s=sub['age'] * 0.8, edgecolors='none')
    plt.axvline(0, color='gray', linestyle='--', alpha=0.5)
    plt.title("US Congressional Votes: 2D PCA Projection (Sept 2019)", fontsize=13, fontweight='bold', pad=12)
    plt.xlabel("Principal Component 1 (z1) — Explains 80.30% of Variance", fontsize=11)
    plt.ylabel("Principal Component 2 (z2) — Explains 5.26% of Variance", fontsize=11)
    plt.legend(frameon=True, loc='upper right')
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "us_pca_2d.png"), dpi=300)
    plt.close()

    # Plot 2 (Matplotlib): Scree & Cumulative Variance
    fig, ax1 = plt.subplots(figsize=(8, 5), dpi=300)
    ax2 = ax1.twinx()
    ax1.bar(eval_df['k'], eval_df['explained_variance'], color='#4a90e2', alpha=0.7, label='Individual Explained Var')
    ax2.plot(eval_df['k'], eval_df['cumulative_variance'], color='#d9534f', marker='o', linewidth=2, label='Cumulative Explained Var')
    ax1.set_xlabel("Number of Principal Components (k)", fontsize=11)
    ax1.set_ylabel("Individual Explained Variance", color='#4a90e2', fontsize=11)
    ax2.set_ylabel("Cumulative Explained Variance", color='#d9534f', fontsize=11)
    ax1.set_title("US Congress: Explained Variance by Component (Scree Plot)", fontsize=13, fontweight='bold', pad=12)
    ax1.xaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    ax1.grid(True, linestyle=':', alpha=0.6)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "us_scree_plot.png"), dpi=300)
    plt.close()

    # Save summary JSON
    us_summary = {
        "country": "United States",
        "legislature": "House of Representatives",
        "session": "116th Congress, 1st Session (Sept 2019)",
        "num_members": int(vote_pivot.shape[0]),
        "num_roll_calls": int(vote_pivot.shape[1]),
        "matrix_rank": rank,
        "pc1_explained_variance": float(evr[0]),
        "pc2_explained_variance": float(evr[1]),
        "total_2d_explained_variance": float(evr.sum()),
        "sign_rule_party_accuracy": sign_accuracy,
        "party_counts": vote_2d['party'].value_counts().to_dict(),
        "dimensions_for_90pct_variance": int(eval_df[eval_df['cumulative_variance'] >= 0.90]['k'].min() if (eval_df['cumulative_variance'] >= 0.90).any() else -1),
        "dimensions_for_95pct_accuracy": int(eval_df[eval_df['classification_accuracy'] >= 0.95]['k'].min() if (eval_df['classification_accuracy'] >= 0.95).any() else -1),
        "accuracy_k1": float(eval_df.loc[eval_df['k'] == 1, 'classification_accuracy'].values[0]),
        "accuracy_k2": float(eval_df.loc[eval_df['k'] == 2, 'classification_accuracy'].values[0]),
        "silhouette_k1": float(eval_df.loc[eval_df['k'] == 1, 'silhouette_score'].values[0]),
        "silhouette_k2": float(eval_df.loc[eval_df['k'] == 2, 'silhouette_score'].values[0])
    }
    with open(os.path.join(TAB_DIR, "us_metrics.json"), "w") as f:
        json.dump(us_summary, f, indent=2)

    print("\nUS Congressional analysis completed successfully.")
    return us_summary, eval_df, vote_2d


if __name__ == "__main__":
    run_us_analysis()
