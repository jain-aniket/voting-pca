<div align="center">

# The Geometry of Democracy
### Dimensionality of Roll-Call Voting Behavior Across 11 World Parliaments

<br/>

<p align="center">
  How does the constitutional design of a government shape how its politicians vote?<br/>
  By running Principal Component Analysis (PCA) on voting records across 11 national legislatures, this project explores a simple question: <strong>Does a two-party system collapse politics into a simple 1D line, while multi-party democracies require rich, multi-dimensional shapes?</strong>
</p>

---

<p align="center">
  <video src="linkedin_post/spinning_legislatures.mp4" poster="linkedin_post/preview_card.png" autoplay loop muted playsinline width="100%">
    <a href="linkedin_post/spinning_legislatures.mp4">Watch the 3D spinning visualization</a>
  </video>
</p>
<p align="center">
  <em>Synchronized 3D rotations of roll-call voting behavior: the <strong>United States</strong> (a clean 1D line), <strong>France</strong> (a 3-way multi-party triangle), and <strong>Brazil</strong> (a high-dimensional coalition cloud).</em>
</p>

</div>

---

## Table of Contents

- [Key Takeaways & Intuition](#key-takeaways--intuition)
- [Cross-National Comparison](#cross-national-comparison)
- [Visual Gallery: Four Democratic Styles](#visual-gallery-four-democratic-styles)
- [Explore All 11 Parliaments](#explore-all-11-parliaments)
- [Comparative Curves across Dimensions](#comparative-curves-across-dimensions)
- [Interactive Portfolio Webpage](#interactive-portfolio-webpage)
- [How It Works](#how-it-works)
- [Data Sources & Acknowledgements](#data-sources--acknowledgements)

---

## Key Takeaways & Intuition

When politicians vote on bills, their choices reflect underlying ideological positions. We mapped voting records from **11 national parliaments** into mathematical spaces using PCA to see how many dimensions are needed to understand each country's politics:

```
       CONSTITUTIONAL DESIGN                       VOTING SHAPE                  DIMENSIONS NEEDED
  ┌────────────────────────────────────┐       ┌────────────────────────┐      ┌────────────────────┐
  │ Two-Party Presidential (US)        │ ────> │ A straight 1D line     │ ───> │ 1 dimension (97%)  │
  ├────────────────────────────────────┤       ├────────────────────────┤      ├────────────────────┤
  │ Westminster Parliamentary (CA, UK) │ ────> │ A flat 2D wedge        │ ───> │ 2 dimensions (99%) │
  ├────────────────────────────────────┤       ├────────────────────────┤      ├────────────────────┤
  │ European Coalitions (FR, DE, SE)   │ ────> │ Multi-sided polygons   │ ───> │ 4 to 5 dimensions  │
  ├────────────────────────────────────┤       ├────────────────────────┤      ├────────────────────┤
  │ Coalition Presidentialism (BR, AR) │ ────> │ A dispersed 3D cloud   │ ───> │ 8 to 10+ dimensions│
  └────────────────────────────────────┘       └────────────────────────┘      └────────────────────┘
```

### The Highlights

- 🇺🇸 **United States — Politics is virtually 1D:** With an entrenched two-party system, the first principal component (PC1) accounts for **55.7% to 80.3%** of all voting variation. A simple linear cutoff on PC1 classifies lawmakers by party with **96.6% accuracy**. Adding higher dimensions barely reveals anything new.
- 🇨🇦 🇬🇧 **Canada & United Kingdom — The Regional Twist:** Party discipline in Westminster systems is very strict, but a single dimension isn't enough. In Canada, because the New Democratic Party (NDP) had a confidence agreement with the governing Liberals, a 1D model completely confuses the two. Adding **PC2 (the Quebec sovereignty axis)** isolates the Bloc Québécois and instantly boosts classification accuracy to **98.8%**.
- 🇫🇷 🇩🇪 🇸🇪 **Continental Europe — Multi-Sided Coalitions:** Proportional representation fosters multiple parties that form shifting coalitions. A single dimension only achieves **44% to 67% accuracy** (France, Germany, Sweden, Denmark). It takes at least **4 to 5 dimensions** to properly separate governing parties from opposition blocs.
- 🇧🇷 🇦🇷 **Latin America — Fluid Coalitions:** In Brazil's chamber of deputies (with 20+ parties and shifting *Centrão* alliances), voting patterns are hyper-diffuse. 1D accuracy is just **36.6%**, the lowest of any country analyzed.

---

## Cross-National Comparison

Here is how all 11 national legislatures compare side by side:

| Country | Legislature | System Type | MPs | Votes | PC1 Var | PC2 Var | PC1–3 Cum | Dims for 80% Var | 1D Accuracy | 2D Accuracy | 5D Accuracy |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 🇺🇸 **United States (Multi-Year)** | House of Representatives | Two-Party Presidential | 438 | 80 | **55.7%** | 10.1% | 71.3% | 6 | **96.6%** | **99.5%** | **100.0%** |
| 🇺🇸 **United States (2019 Ref)** | House of Representatives | Two-Party Presidential | 441 | 41 | **80.3%** | 5.3% | 87.6% | **1** | **98.0%** | **99.3%** | **99.5%** |
| 🇨🇦 **Canada** | House of Commons | Westminster Multi-Party | 336 | 56 | **78.2%** | 11.4% | 92.5% | **2** | **91.1%** | **98.8%** | **100.0%** |
| 🇬🇧 **United Kingdom** | House of Commons | Westminster Multi-Party | 626 | 24 | **59.6%** | 19.3% | 85.9% | **3** | **93.3%** | **93.9%** | **94.7%** |
| 🇩🇰 **Denmark** | Folketinget | Nordic Consensus Coalition | 113 | 35 | **47.9%** | 21.4% | 81.3% | **3** | 55.2% | 72.4% | 82.8% |
| 🇫🇮 **Finland** | Eduskunta | Nordic Multi-Party | 199 | 15 | **46.6%** | 17.2% | 77.2% | 5 | 53.8% | 57.8% | 63.8% |
| 🇩🇪 **Germany** | Bundestag | Mixed-Member Parliamentary | 296 | 30 | **39.3%** | 25.2% | 66.8% | 4 | 44.3% | 48.0% | 61.8% |
| 🇨🇱 **Chile** | Senado | Bicameral Presidential | 34 | 58 | **36.5%** | 6.7% | 52.4% | $>10$ | 49.4% | 52.4% | 65.9% |
| 🇫🇷 **France** | Assemblée Nationale | Semi-Presidential Multi-Party | 589 | 57 | **32.3%** | 7.0% | 44.8% | $>10$ | 67.2% | 74.4% | 76.9% |
| 🇦🇷 **Argentina** | Cámara de Diputados | Coalitional Presidential | 259 | 60 | **30.9%** | 18.0% | 55.5% | 10 | 46.7% | 52.9% | 54.8% |
| 🇸🇪 **Sweden** | Riksdagen | Nordic Bloc Multi-Party | 363 | 60 | **27.6%** | 18.1% | 56.5% | $>10$ | 67.5% | 84.6% | 88.0% |
| 🇧🇷 **Brazil** | Câmara dos Deputados | Coalitional Presidential | 538 | 60 | **48.4%** | 6.8% | 60.1% | $>10$ | **36.6%** | 42.8% | 53.3% |

---

## Visual Gallery: Four Democratic Styles

Click any chart below to open its interactive 3D WebGL plot in your browser:

| 🇺🇸 **United States (Two-Party)** | 🇨🇦 **Canada (Westminster)** |
| :---: | :---: |
| [![US 3D PCA](output/figures/us_multiyear_pca_3d.png)](output/figures/us_multiyear_pca_3d.html) | [![Canada 3D PCA](output/figures/canada_pca_3d.png)](output/figures/canada_pca_3d.html) |
| **A clean 1D line:** Democrats (blue) and Republicans (red) sit on opposite ends of a single axis. There are virtually no cross-party coalitions. | **A flat 2D wedge:** PC1 captures Government vs. Opposition, while PC2 captures Quebec sovereignty (Bloc Québécois). |
| 🇫🇷 **France (Multi-Party Coalition)** | 🇧🇷 **Brazil (Coalition Presidentialism)** |
| [![France 3D PCA](output/figures/france_pca_3d.png)](output/figures/france_pca_3d.html) | [![Brazil 3D PCA](output/figures/brazil_pca_3d.png)](output/figures/brazil_pca_3d.html) |
| **A 3-way political triangle:** Lawmakers cluster into three clear groups: Macron's center alliance, the left NUPES bloc, and the right-wing RN. | **A dispersed 3D cloud:** With over 20 parties and fluid deal-making, party discipline breaks down into a complex cloud. |

---

## Explore All 11 Parliaments

Every country has an interactive 3D WebGL scatter plot that you can spin, zoom, and hover over to inspect individual members and parties:

<details open>
<summary><strong>Click to view links for all 11 chambers</strong></summary>
<br/>

| Country | 3D Interactive Plot | 2D Principal Plane | Scree Variance Plot |
| :--- | :---: | :---: | :---: |
| 🇺🇸 **United States (Multi-Year)** | [Open 3D](output/figures/us_multiyear_pca_3d.html) | [Open 2D](output/figures/us_multiyear_pca_2d.html) | [Open Scree](output/figures/us_multiyear_scree_plot.html) |
| 🇺🇸 **United States (2019 Ref)** | [Open 2D](output/figures/us_pca_2d.html) | [Open 2D](output/figures/us_pca_2d.html) | [Open Scree](output/figures/us_scree_plot.html) |
| 🇨🇦 **Canada** | [Open 3D](output/figures/canada_pca_3d.html) | [Open 2D](output/figures/canada_pca_2d.html) | [Open Scree](output/figures/canada_scree_plot.html) |
| 🇬🇧 **United Kingdom** | [Open 3D](output/figures/uk_pca_3d.html) | [Open 2D](output/figures/uk_pca_2d.html) | [Open Scree](output/figures/uk_scree_plot.html) |
| 🇫🇷 **France** | [Open 3D](output/figures/france_pca_3d.html) | [Open 2D](output/figures/france_pca_2d.html) | [Open Scree](output/figures/france_scree_plot.html) |
| 🇩🇪 **Germany** | [Open 3D](output/figures/germany_pca_3d.html) | [Open 2D](output/figures/germany_pca_2d.html) | [Open Scree](output/figures/germany_scree_plot.html) |
| 🇸🇪 **Sweden** | [Open 3D](output/figures/sweden_pca_3d.html) | [Open 2D](output/figures/sweden_pca_2d.html) | [Open Scree](output/figures/sweden_scree_plot.html) |
| 🇩🇰 **Denmark** | [Open 3D](output/figures/denmark_pca_3d.html) | [Open 2D](output/figures/denmark_pca_2d.html) | [Open Scree](output/figures/denmark_scree_plot.html) |
| 🇫🇮 **Finland** | [Open 3D](output/figures/finland_pca_3d.html) | [Open 2D](output/figures/finland_pca_2d.html) | [Open Scree](output/figures/finland_scree_plot.html) |
| 🇧🇷 **Brazil** | [Open 3D](output/figures/brazil_pca_3d.html) | [Open 2D](output/figures/brazil_pca_2d.html) | [Open Scree](output/figures/brazil_scree_plot.html) |
| 🇦🇷 **Argentina** | [Open 3D](output/figures/argentina_pca_3d.html) | [Open 2D](output/figures/argentina_pca_2d.html) | [Open Scree](output/figures/argentina_scree_plot.html) |
| 🇨🇱 **Chile** | [Open 3D](output/figures/chile_pca_3d.html) | [Open 2D](output/figures/chile_pca_2d.html) | [Open Scree](output/figures/chile_scree_plot.html) |

</details>

---

## Comparative Curves across Dimensions

<p align="center">
  <img src="output/figures/comparison_summary_grid.png" alt="Cross-National Comparative Curves: Scree, Cumulative Variance, Accuracy, Silhouette" width="100%" />
</p>
<p align="center">
  <em>How key metrics evolve as more dimensions ($k \in [1, 10]$) are added: (A) Scree decay, (B) Cumulative variance explained, (C) Cross-validated party classification accuracy, and (D) Cluster separability.</em>
</p>

### What the Curves Tell Us

1. **The Scree Drop-off:** In the United States, eigenvalue $\lambda_1$ dwarfs all others; the curve plummets immediately after dimension 1. In multi-party systems, eigenvalues decrease smoothly and gradually.
2. **Accuracy Gains per Dimension:** In two-party systems, one dimension is all you need. In Westminster systems, adding a second dimension solves regional party distinctions. In European coalitions, accuracy continues to climb steadily up through 5 dimensions.

---

## Interactive Portfolio Webpage

This repository includes a standalone web showcase in [`webpage/index.html`](webpage/index.html):
- Interactive WebGL 3D views with one-click toggling across all 11 countries.
- Switch between 3D manifolds, 2D planes, and scree plots.
- Context cards displaying MP counts, roll-call divisions, and political analysis.

### Quick Local Preview
```bash
cd webpage
python3 -m http.server 8000
# Visit http://localhost:8000 in your browser
```

### 1-Click GitHub Pages Hosting
1. Go to your repository settings on GitHub: **Settings** $\rightarrow$ **Pages**.
2. Under **Source**, choose **Deploy from a branch**.
3. Set the branch to `main` and folder to `/webpage`.
4. Your interactive showcase will be live at `https://<your-username>.github.io/<repo-name>/`.

---

## How It Works

1. **Binary Voting Matrix:** For each parliament, we construct a table of $N$ politicians $\times$ $M$ votes, where $1$ is a "Yea" and $0$ is a "Nay".
2. **Handling Absences:** Missing votes and abstentions are imputed using the average "Yea" rate for that specific vote, following spatial voting conventions.
3. **Principal Component Analysis:** We center the matrix and use Singular Value Decomposition (SVD) to find the primary directions of political alignment.
4. **Validation:** We use 5-fold cross-validation with logistic regression to test how reliably each legislator's coordinates in $k$ dimensions predict their political party.

---

## Data Sources & Acknowledgements

Official parliamentary records and open data portals:

- **United States:** [Voteview.com](https://voteview.com/) & [GovTrack](https://theunitedstates.io/)
- **Canada:** [OurCommons.ca](https://www.ourcommons.ca/) Open Data
- **United Kingdom:** [UK Parliament CommonsVotes API](https://commonsvotes.parliament.uk/)
- **France:** [Assemblée Nationale Open Data](https://data.assemblee-nationale.fr/)
- **Germany:** [Abgeordnetenwatch.de API](https://www.abgeordnetenwatch.de/api)
- **Sweden:** [Riksdagens Öppna Data](https://data.riksdagen.se/)
- **Denmark:** [Folketinget OData API](https://oda.ft.dk/)
- **Finland:** [Eduskunta Avoin Data](https://avoindata.eduskunta.fi/)
- **Brazil:** [Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br/)
- **Argentina:** [Honorable Cámara de Diputados (HCDN)](https://www.diputados.gov.ar/)
- **Chile:** [Senado de Chile Open Data](https://www.senado.cl/)
