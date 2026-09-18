"""
Object-Oriented Framework for Legislative Roll-Call PCA Analysis.
Supports unified data loading, binary matrix pivoting, PCA fitting, 
cross-validated dimensional utility evaluation, interactive 2D/3D Plotly 
visualizations, and static publication-grade figures.
"""

import os
import json
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score

# Styling
plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
FONT_FAMILY = "Helvetica, Arial, sans-serif"


class CountryAnalysis:
    """
    Base Object-Oriented Class for legislative PCA analysis of any country.
    """
    def __init__(
        self,
        country_id: str,
        country_name: str,
        parliament_name: str,
        system_type: str,
        raw_data_file: str,
        party_colors: dict = None,
        min_votes_per_mp: int = 5,
        party_mapping: dict = None
    ):
        self.country_id = country_id
        self.country_name = country_name
        self.parliament_name = parliament_name
        self.system_type = system_type
        self.raw_data_file = raw_data_file
        self.party_colors = party_colors or {}
        self.min_votes_per_mp = min_votes_per_mp
        self.party_mapping = party_mapping or {}

        # Analysis state
        self.df_raw = None
        self.df_votes = None  # Pivoted binary matrix (MPs x Roll Calls)
        self.member_meta = None
        self.pca = None
        self.Z = None  # Principal component scores (MPs x n_components)
        self.evr = None
        self.cum_evr = None
        self.metrics = {}

    def load_data(self):
        """Loads and standardizes raw CSV data."""
        if not os.path.exists(self.raw_data_file):
            raise FileNotFoundError(f"Data file not found: {self.raw_data_file}")

        df = pd.read_csv(self.raw_data_file)
        
        # Standardize column names
        rename_map = {}
        for col in df.columns:
            cl = col.lower().strip()
            if cl in ['roll_call', 'vote_number', 'division_id', 'votering_id', 'idvotacao', 'acta_id', 'aanestysid']:
                rename_map[col] = 'roll_call'
            elif cl in ['person_id', 'member_id', 'intressent_id', 'deputado_id', 'diputado_nombre', 'edustajahenkilonumero', 'icpsr']:
                rename_map[col] = 'person_id'
            elif cl in ['name', 'bioname', 'namn', 'deputado_nome', 'diputado_nombre', 'parlamentario']:
                rename_map[col] = 'name'
            elif cl in ['party', 'parti', 'bloque', 'deputado_siglapartido', 'edustajaryhmalyhenne']:
                rename_map[col] = 'party'
            elif cl in ['is_yea', 'voto_bin']:
                rename_map[col] = 'is_yea'

        df = df.rename(columns=rename_map)

        if 'party' in df.columns and self.party_mapping:
            df['party'] = df['party'].map(lambda p: self.party_mapping.get(str(p).strip(), str(p).strip()))

        if 'name' not in df.columns and 'person_id' in df.columns:
            df['name'] = df['person_id'].astype(str)

        self.df_raw = df
        return self

    def clean_and_pivot(self):
        """
        Pivots voting records into an (MP x Roll Call) matrix with {0, 1} values.
        Imputes missing values with vote column means (standard roll call centering).
        """
        if self.df_raw is None:
            self.load_data()

        df = self.df_raw.dropna(subset=['person_id', 'roll_call', 'is_yea']).copy()

        # Build MP metadata lookup
        meta_dict = {}
        for _, r in df.iterrows():
            pid = str(r['person_id'])
            if pid not in meta_dict:
                meta_dict[pid] = {
                    'person_id': pid,
                    'name': str(r.get('name', pid)),
                    'party': str(r.get('party', 'Unknown')),
                    'state': str(r.get('state', ''))
                }

        # Filter roll calls that have some variance (remove unanimous votes)
        rc_std = df.groupby('roll_call')['is_yea'].std()
        valid_rcs = rc_std[rc_std > 0.05].index
        df = df[df['roll_call'].isin(valid_rcs)]

        # Pivot to MP x Roll Call
        pivoted = df.pivot_table(index='person_id', columns='roll_call', values='is_yea', aggfunc='mean')

        # Filter MPs with too few votes
        vote_counts = pivoted.notna().sum(axis=1)
        valid_mps = vote_counts[vote_counts >= self.min_votes_per_mp].index
        pivoted = pivoted.loc[valid_mps]

        # Drop any columns that became completely empty
        pivoted = pivoted.dropna(axis=1, how='all')

        # Impute missing votes with column means (neutral stance), then 0.0 for any remaining
        col_means = pivoted.mean(axis=0)
        imputed = pivoted.fillna(col_means).fillna(0.0)

        # Drop any rows that are somehow still empty or constant
        self.df_votes = imputed
        self.member_meta = pd.DataFrame([meta_dict[str(pid)] for pid in self.df_votes.index])
        self.member_meta.set_index('person_id', drop=False, inplace=True)
        return self

    def fit_pca(self, max_components: int = 10):
        """
        Fits PCA on centered vote matrix and computes dimensional metrics.
        """
        if self.df_votes is None:
            self.clean_and_pivot()

        X = self.df_votes.values
        # Center data
        X_centered = X - np.mean(X, axis=0)

        n_comp = min(max_components, X.shape[0] - 1, X.shape[1])
        self.pca = PCA(n_components=n_comp)
        self.Z = self.pca.fit_transform(X_centered)
        self.evr = self.pca.explained_variance_ratio_
        self.cum_evr = np.cumsum(self.evr)

        # Store component coordinates in member_meta
        for k in range(n_comp):
            self.member_meta[f'PC{k+1}'] = self.Z[:, k]

        return self

    def evaluate_metrics(self, max_k: int = 10):
        """
        Evaluates party classification accuracy (5-fold Stratified CV) and 
        cluster separation (Silhouette, Calinski-Harabasz, Davies-Bouldin) for k = 1..max_k.
        """
        if self.Z is None:
            self.fit_pca(max_components=max_k)

        y = np.array(self.member_meta['party'].values, dtype=str)
        # Filter parties with at least 3 members for evaluation
        party_counts = pd.Series(y).value_counts()
        eligible_parties = party_counts[party_counts >= 3].index

        mask = np.isin(y, eligible_parties)
        y_filt = np.array(y[mask], dtype=str)
        Z_filt = np.array(self.Z[mask], dtype=float)

        n_comp = min(max_k, self.Z.shape[1])
        k_range = list(range(1, n_comp + 1))

        cv_accs = []
        sil_scores = []
        ch_scores = []
        db_scores = []

        for k in k_range:
            Z_sub = np.ascontiguousarray(Z_filt[:, :k])

            # 1. Cross-Validation Accuracy
            if len(eligible_parties) >= 2 and len(y_filt) >= 10:
                min_class_count = int(party_counts[eligible_parties].min())
                n_splits = int(min(5, min_class_count))
                if n_splits >= 2:
                    try:
                        cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
                        clf = LogisticRegression(max_iter=1000)
                        scores = cross_val_score(clf, Z_sub, y_filt, cv=cv, scoring='accuracy')
                        cv_accs.append(float(np.mean(scores)))
                    except Exception as e:
                        cv_accs.append(float(np.nan))
                else:
                    cv_accs.append(float(np.nan))
            else:
                cv_accs.append(float(np.nan))

            # 2. Cluster Separation
            if len(eligible_parties) >= 2 and len(y_filt) > len(eligible_parties):
                try:
                    s_score = float(silhouette_score(Z_sub, y_filt))
                    ch_score = float(calinski_harabasz_score(Z_sub, y_filt))
                    db_score = float(davies_bouldin_score(Z_sub, y_filt))
                except Exception:
                    s_score, ch_score, db_score = np.nan, np.nan, np.nan
            else:
                s_score, ch_score, db_score = np.nan, np.nan, np.nan

            sil_scores.append(s_score)
            ch_scores.append(ch_score)
            db_scores.append(db_score)

        # Calculate dimensions to benchmarks
        k_80 = int(np.argmax(self.cum_evr >= 0.80) + 1) if np.any(self.cum_evr >= 0.80) else None
        k_90 = int(np.argmax(self.cum_evr >= 0.90) + 1) if np.any(self.cum_evr >= 0.90) else None

        k_acc90 = None
        k_acc95 = None
        for i, acc in enumerate(cv_accs):
            if not np.isnan(acc):
                if acc >= 0.90 and k_acc90 is None:
                    k_acc90 = i + 1
                if acc >= 0.95 and k_acc95 is None:
                    k_acc95 = i + 1

        self.metrics = {
            'country_id': self.country_id,
            'country_name': self.country_name,
            'parliament_name': self.parliament_name,
            'system_type': self.system_type,
            'num_mps': int(self.df_votes.shape[0]),
            'num_roll_calls': int(self.df_votes.shape[1]),
            'num_parties': int(len(eligible_parties)),
            'top_parties': party_counts.head(8).to_dict(),
            'explained_variance_ratio': [float(x) for x in self.evr],
            'cumulative_variance_ratio': [float(x) for x in self.cum_evr],
            'k_values': k_range,
            'cv_accuracy': cv_accs,
            'silhouette_score': sil_scores,
            'calinski_harabasz': ch_scores,
            'davies_bouldin': db_scores,
            'k_for_80_var': k_80,
            'k_for_90_var': k_90,
            'k_for_90_acc': k_acc90,
            'k_for_95_acc': k_acc95,
            'pc1_evr': float(self.evr[0]),
            'pc2_evr': float(self.evr[1]) if len(self.evr) > 1 else 0.0,
            'pc3_evr': float(self.evr[2]) if len(self.evr) > 2 else 0.0
        }
        return self

    def plot_2d_interactive(self, output_html: str):
        """Creates interactive 2D Plotly scatter plot."""
        os.makedirs(os.path.dirname(output_html), exist_ok=True)
        df_plot = self.member_meta.copy()

        pc1_pct = self.evr[0] * 100
        pc2_pct = self.evr[1] * 100 if len(self.evr) > 1 else 0.0

        fig = px.scatter(
            df_plot,
            x='PC1',
            y='PC2',
            color='party',
            color_discrete_map=self.party_colors,
            hover_name='name',
            hover_data=['party', 'state'] if 'state' in df_plot.columns else ['party'],
            title=f"<b>{self.country_name} — 2D PCA of Legislative Voting</b><br>"
                  f"<sup>{self.parliament_name} | {df_plot.shape[0]} MPs × {self.df_votes.shape[1]} Roll Calls</sup>",
            labels={
                'PC1': f"PC1 ({pc1_pct:.1f}% Variance)",
                'PC2': f"PC2 ({pc2_pct:.1f}% Variance)",
                'party': 'Party / Bloc'
            },
            template='plotly_white'
        )

        fig.update_traces(marker=dict(size=8, opacity=0.85, line=dict(width=0.5, color='white')))
        fig.update_layout(
            font=dict(family=FONT_FAMILY, size=12),
            title_font=dict(size=18),
            legend=dict(title_text="Party", orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
            margin=dict(l=60, r=40, t=80, b=90),
            height=650
        )
        fig.write_html(output_html, include_plotlyjs='cdn')
        return self

    def plot_3d_interactive(self, output_html: str):
        """Creates interactive 3D Plotly scatter plot."""
        os.makedirs(os.path.dirname(output_html), exist_ok=True)
        df_plot = self.member_meta.copy()

        pc1_pct = self.evr[0] * 100
        pc2_pct = self.evr[1] * 100 if len(self.evr) > 1 else 0.0
        pc3_pct = self.evr[2] * 100 if len(self.evr) > 2 else 0.0

        fig = px.scatter_3d(
            df_plot,
            x='PC1',
            y='PC2',
            z='PC3',
            color='party',
            color_discrete_map=self.party_colors,
            hover_name='name',
            hover_data=['party', 'state'] if 'state' in df_plot.columns else ['party'],
            title=f"<b>{self.country_name} — 3D PCA of Legislative Voting</b><br>"
                  f"<sup>{self.parliament_name} | {df_plot.shape[0]} MPs × {self.df_votes.shape[1]} Roll Calls</sup>",
            labels={
                'PC1': f"PC1 ({pc1_pct:.1f}%)",
                'PC2': f"PC2 ({pc2_pct:.1f}%)",
                'PC3': f"PC3 ({pc3_pct:.1f}%)",
                'party': 'Party / Bloc'
            },
            template='plotly_white'
        )

        fig.update_traces(marker=dict(size=5, opacity=0.85, line=dict(width=0.4, color='white')))
        fig.update_layout(
            font=dict(family=FONT_FAMILY, size=11),
            title_font=dict(size=18),
            legend=dict(title_text="Party", orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
            scene=dict(
                xaxis_title=f"PC1 ({pc1_pct:.1f}%)",
                yaxis_title=f"PC2 ({pc2_pct:.1f}%)",
                zaxis_title=f"PC3 ({pc3_pct:.1f}%)",
                camera=dict(eye=dict(x=1.5, y=1.5, z=1.2))
            ),
            margin=dict(l=40, r=40, t=80, b=80),
            height=700
        )
        fig.write_html(output_html, include_plotlyjs='cdn')
        return self

    def plot_scree(self, output_html: str):
        """Creates Plotly scree and cumulative variance plot."""
        os.makedirs(os.path.dirname(output_html), exist_ok=True)
        k_vals = list(range(1, len(self.evr) + 1))
        evr_pct = [x * 100 for x in self.evr]
        cum_pct = [x * 100 for x in self.cum_evr]

        fig = go.Figure()

        # Individual EVR Bars
        fig.add_trace(go.Bar(
            x=[f"PC{k}" for k in k_vals],
            y=evr_pct,
            name="Individual Variance (%)",
            marker_color="#3366CC",
            opacity=0.8
        ))

        # Cumulative EVR Line
        fig.add_trace(go.Scatter(
            x=[f"PC{k}" for k in k_vals],
            y=cum_pct,
            name="Cumulative Variance (%)",
            mode="lines+markers",
            line=dict(color="#DC3912", width=3),
            marker=dict(size=8, color="#DC3912")
        ))

        # Threshold lines
        fig.add_hline(y=80, line_dash="dash", line_color="green", annotation_text="80% Threshold", annotation_position="bottom right")
        fig.add_hline(y=90, line_dash="dot", line_color="purple", annotation_text="90% Threshold", annotation_position="top right")

        fig.update_layout(
            title=f"<b>{self.country_name} — Scree & Cumulative Variance Plot</b><br>"
                  f"<sup>PC1 explains {evr_pct[0]:.1f}%, PC1-3 explain {cum_pct[min(2, len(cum_pct)-1)]:.1f}%</sup>",
            xaxis_title="Principal Component",
            yaxis_title="Variance Explained (%)",
            yaxis=dict(range=[0, 105]),
            template="plotly_white",
            font=dict(family=FONT_FAMILY, size=12),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=60, r=40, t=90, b=60),
            height=500
        )
        fig.write_html(output_html, include_plotlyjs='cdn')
        return self

    def plot_static_figures(self, output_dir: str):
        """Generates static publication-grade Matplotlib PNGs."""
        os.makedirs(output_dir, exist_ok=True)
        df_plot = self.member_meta.copy()

        # 1. Static 2D
        fig, ax = plt.subplots(figsize=(9, 7), dpi=300)
        for party, grp in df_plot.groupby('party'):
            color = self.party_colors.get(party, '#888888')
            ax.scatter(grp['PC1'], grp['PC2'], label=party, c=color, alpha=0.8, edgecolors='white', linewidth=0.5, s=45)

        ax.set_title(f"{self.country_name} — 2D PCA of Legislative Voting\n({self.parliament_name})", fontsize=13, fontweight='bold')
        ax.set_xlabel(f"PC1 ({self.evr[0]*100:.1f}% Variance)", fontsize=11)
        ax.set_ylabel(f"PC2 ({self.evr[1]*100:.1f}% Variance)", fontsize=11)
        ax.legend(bbox_to_anchor=(1.04, 1), loc="upper left", frameon=True, fontsize=9)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, f"{self.country_id}_pca_2d.png"))
        plt.close(fig)

        # 2. Static 3D
        if self.Z.shape[1] >= 3:
            fig = plt.figure(figsize=(9, 7), dpi=300)
            ax3 = fig.add_subplot(111, projection='3d')
            for party, grp in df_plot.groupby('party'):
                color = self.party_colors.get(party, '#888888')
                ax3.scatter(grp['PC1'], grp['PC2'], grp['PC3'], label=party, c=color, alpha=0.8, edgecolors='white', linewidth=0.4, s=35)

            ax3.set_title(f"{self.country_name} — 3D PCA of Legislative Voting", fontsize=13, fontweight='bold')
            ax3.set_xlabel(f"PC1 ({self.evr[0]*100:.1f}%)", fontsize=10)
            ax3.set_ylabel(f"PC2 ({self.evr[1]*100:.1f}%)", fontsize=10)
            ax3.set_zlabel(f"PC3 ({self.evr[2]*100:.1f}%)", fontsize=10)
            ax3.legend(bbox_to_anchor=(1.15, 1), loc="upper left", frameon=True, fontsize=8)
            plt.tight_layout()
            plt.savefig(os.path.join(output_dir, f"{self.country_id}_pca_3d.png"))
            plt.close(fig)

        # 3. Static Scree Plot
        fig, ax1 = plt.subplots(figsize=(8, 5), dpi=300)
        k_vals = range(1, len(self.evr) + 1)
        evr_pct = self.evr * 100
        cum_pct = self.cum_evr * 100

        ax1.bar(k_vals, evr_pct, color='#3366CC', alpha=0.75, label='Individual EVR (%)')
        ax1.set_xlabel('Principal Component', fontsize=11)
        ax1.set_ylabel('Individual Variance (%)', color='#3366CC', fontsize=11)
        ax1.set_ylim(0, max(evr_pct) * 1.15)

        ax2 = ax1.twinx()
        ax2.plot(k_vals, cum_pct, color='#DC3912', marker='o', linewidth=2, label='Cumulative EVR (%)')
        ax2.axhline(80, color='green', linestyle='--', alpha=0.7, label='80% Variance')
        ax2.axhline(90, color='purple', linestyle=':', alpha=0.7, label='90% Variance')
        ax2.set_ylabel('Cumulative Variance (%)', color='#DC3912', fontsize=11)
        ax2.set_ylim(0, 105)

        plt.title(f"{self.country_name} — Scree & Cumulative Variance", fontsize=12, fontweight='bold')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, f"{self.country_id}_scree_plot.png"))
        plt.close(fig)

        return self

    def export_summary(self, output_dir: str):
        """Exports metrics and summary to JSON."""
        os.makedirs(output_dir, exist_ok=True)
        json_path = os.path.join(output_dir, f"{self.country_id}_metrics.json")
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.metrics, f, indent=2)
        return self

    def run_full_pipeline(self, output_figures_dir: str, output_tables_dir: str):
        """Executes full analysis pipeline and generates all outputs."""
        print(f"[{self.country_id.upper()}] Running analysis pipeline for {self.country_name}...")
        self.load_data()
        self.clean_and_pivot()
        self.fit_pca(max_components=10)
        self.evaluate_metrics(max_k=10)

        # Plots
        h2d = os.path.join(output_figures_dir, f"{self.country_id}_pca_2d.html")
        h3d = os.path.join(output_figures_dir, f"{self.country_id}_pca_3d.html")
        hscree = os.path.join(output_figures_dir, f"{self.country_id}_scree_plot.html")

        self.plot_2d_interactive(h2d)
        self.plot_3d_interactive(h3d)
        self.plot_scree(hscree)
        self.plot_static_figures(output_figures_dir)
        self.export_summary(output_tables_dir)

        print(f"  ✓ {self.country_name}: PC1={self.evr[0]*100:.1f}%, PC2={self.evr[1]*100:.1f}%, "
              f"k_80={self.metrics['k_for_80_var']}, k_acc90={self.metrics['k_for_90_acc']}")
        return self
