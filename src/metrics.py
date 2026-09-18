"""
Shared metrics and dimensionality reduction evaluation utilities.
Evaluates explained variance, classification accuracy, and cluster separability
across varying numbers of PCA dimensions.
"""

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import silhouette_score, calinski_harabasz_score, davies_bouldin_score
from sklearn.preprocessing import LabelEncoder


def run_pca_evaluation(X, labels, max_k=10, random_state=42):
    """
    Evaluates PCA across dimensions k = 1 to max_k:
      - Explained variance ratio (individual and cumulative)
      - Cross-validated classification accuracy (predicting party from k dimensions)
      - Cluster separability (Silhouette, Calinski-Harabasz, Davies-Bouldin)
    
    Parameters:
    -----------
    X : np.ndarray or pd.DataFrame of shape (n_samples, n_features)
    labels : array-like of shape (n_samples,) with party labels
    max_k : int, maximum number of PCA components to evaluate
    random_state : int
    
    Returns:
    --------
    results_df : pd.DataFrame with metrics for each k
    pca_model : fitted PCA model with max_k components
    Z : transformed data of shape (n_samples, max_k)
    """
    n_samples, n_features = X.shape
    max_k = min(max_k, n_samples - 1, n_features)
    
    # Fit full PCA up to max_k
    pca_model = PCA(n_components=max_k, random_state=random_state)
    Z = pca_model.fit_transform(X)
    
    explained_var = pca_model.explained_variance_ratio_
    cumulative_var = np.cumsum(explained_var)
    
    # Filter out missing or rare labels for classification & clustering
    valid_mask = pd.notna(labels)
    labels_clean = np.array(labels)[valid_mask]
    Z_clean = Z[valid_mask]
    
    # Keep classes with at least 3 samples for cross-validation
    label_counts = pd.Series(labels_clean).value_counts()
    frequent_classes = label_counts[label_counts >= 3].index
    class_mask = np.isin(labels_clean, frequent_classes)
    
    labels_cv = labels_clean[class_mask]
    Z_cv = Z_clean[class_mask]
    
    le = LabelEncoder()
    y_encoded = le.fit_transform(labels_cv)
    n_classes = len(np.unique(y_encoded))
    
    rows = []
    
    for k in range(1, max_k + 1):
        Z_k = Z_cv[:, :k]
        
        # 1. Classification accuracy (predict party from k components)
        # Using StratifiedKFold to handle multi-class imbalances
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_state)
        # For k=1 in binary case, logistic regression is equivalent to finding optimal threshold
        clf = LogisticRegression(max_iter=1000, random_state=random_state, C=1.0)
        cv_scores = cross_val_score(clf, Z_k, y_encoded, cv=cv, scoring='accuracy')
        clf_acc = float(np.mean(cv_scores))
        clf_std = float(np.std(cv_scores))
        
        # 2. Cluster separability metrics
        # Silhouette requires at least 2 dimensions for standard distance metrics, but can be computed in 1D
        if n_classes > 1 and len(Z_k) > n_classes:
            try:
                sil = float(silhouette_score(Z_k, y_encoded))
            except Exception:
                sil = np.nan
            try:
                ch = float(calinski_harabasz_score(Z_k, y_encoded))
            except Exception:
                ch = np.nan
            try:
                db = float(davies_bouldin_score(Z_k, y_encoded))
            except Exception:
                db = np.nan
        else:
            sil, ch, db = np.nan, np.nan, np.nan
            
        rows.append({
            'k': k,
            'explained_variance': float(explained_var[k - 1]),
            'cumulative_variance': float(cumulative_var[k - 1]),
            'classification_accuracy': clf_acc,
            'classification_std': clf_std,
            'silhouette_score': sil,
            'calinski_harabasz': ch,
            'davies_bouldin': db
        })
        
    results_df = pd.DataFrame(rows)
    return results_df, pca_model, Z
