# Portfolio Showcase Website: The Geometry of Democracy

A production-ready, warm mature editorial data science portfolio showcase website investigating roll-call voting dimensionality across 11 world parliaments using Principal Component Analysis. Styled in an ivory, cream, tan, and redwood bark aesthetic.

## Key Features

- **Side-by-Side 3D Video Showcase**: Embedded HD animation demonstrating synchronized 3D rotating manifolds for the United States, France, and Brazil.
- **Interactive 11-Country 3D Explorer**:
  - Toggle between all 11 national legislatures with one click.
  - Interactive WebGL 3D scatter plots with rotation, zoom, party color-coding, and member hover inspection.
  - View switcher for 3D Manifolds, 2D Principal Planes, Scree Curves, and 300 DPI publication graphics.
  - Dynamic sidebar displaying MP counts, roll call divisions, variance explained, classification accuracy, and deep political science analysis.
- **Cross-National Comparison Matrix**: Filterable table comparing constitutional systems (Presidential, Westminster, Nordic Consensus, Continental Coalition).
- **Comparative Curves**: Embedded interactive Plotly curves comparing cumulative variance and cross-validated accuracy vs dimensions $k \in [1, 10]$.
- **Mathematical Methodology**: Formal formulations for roll-call matrices, mean-centered imputation, Singular Value Decomposition, and spatial voting models.
- **LinkedIn Integration**: Built-in modal with one-click copy of the accompanying LinkedIn post text and direct download of the video.

## Local Preview

To view the website locally, launch a local HTTP server from the `webpage/` directory:

```bash
cd webpage
python3 -m http.server 8000
```

Then open your browser to `http://localhost:8000`.

## 1-Click Deployment to GitHub Pages

To publish this portfolio site live on GitHub Pages:

1. Create a public repository (e.g. `voting-pca`).
2. Push this repository to GitHub.
3. In your repository settings, navigate to **Settings > Pages**.
4. Set the **Source** to `Deploy from a branch`.
5. Select branch `main` and folder `/webpage` (or copy the contents of `webpage/` to root / `docs/`).
6. Your live showcase site will be published at `https://<your-username>.github.io/<repo-name>/`.
