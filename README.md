# The Geometry of Democracy

How many dimensions does a country's politics have? This project runs principal component analysis on roll-call votes from 11 national legislatures and measures how much of each one's voting behavior a single left-right axis can explain.

![Spinning 3D PCA of the US, France and Brazil](docs/spinning.gif)

*Each dot is a legislator placed by their voting record. The US House collapses into a line, France splits into separate blocs, and Brazil's fragmented coalitions blur into a cloud.*

## The finding

Constitutional design shapes the geometry of voting. In a two-party presidential system like the US, the first principal component alone predicts a member's party almost perfectly. Westminster parliaments need a second axis, which in Canada turns out to be Quebec sovereignty and is what separates the Bloc Québécois from everyone else. Proportional multi-party systems in Europe need four or five dimensions before parties become separable, and coalition presidentialism in Latin America barely separates at all.

| Country | System | Party accuracy, 1 dimension | Party accuracy, 5 dimensions |
| :--- | :--- | :---: | :---: |
| United States | Two-party presidential | 97% | 100% |
| United Kingdom | Westminster | 93% | 95% |
| Canada | Westminster multi-party | 91% | 100% |
| Germany | Parliamentary coalition | 68% | 96% |
| Sweden | Nordic bloc politics | 67% | 88% |
| France | Semi-presidential multi-party | 67% | 77% |
| Denmark | Nordic consensus | 60% | 82% |
| Finland | Nordic open-list | 56% | 64% |
| Argentina | Coalitional presidential | 48% | 55% |
| Chile | Coalitional presidential | 39% | 58% |
| Brazil | Fragmented coalition presidential | 37% | 53% |

## Four styles of democracy

Click any plot to open the interactive 3D version.

| United States | Canada |
| :---: | :---: |
| [![US](output/figures/us_multiyear_pca_3d.png)](output/figures/us_multiyear_pca_3d.html) | [![Canada](output/figures/canada_pca_3d.png)](output/figures/canada_pca_3d.html) |
| Democrats and Republicans sit at opposite ends of one axis with almost no overlap. | The first axis is government versus opposition. The second isolates the Bloc Québécois. |
| **France** | **Brazil** |
| [![France](output/figures/france_pca_3d.png)](output/figures/france_pca_3d.html) | [![Brazil](output/figures/brazil_pca_3d.png)](output/figures/brazil_pca_3d.html) |
| Deputies cluster into distinct blocs that no single line can order. | With more than 20 parties and shifting alliances, party lines mostly dissolve. |

## How accuracy grows with dimensions

![Scree, cumulative variance, accuracy and silhouette curves](output/figures/comparison_summary_grid.png)

The scree curve for the US drops off a cliff after the first component, while multi-party systems decay gradually. The accuracy panel shows the same story from the other side: two-party systems are solved at one dimension, while European coalitions keep improving through the fifth.

## Method

1. **Vote matrix.** Each legislature becomes a matrix of members by roll calls, with yea as 1 and nay as 0.
2. **Missing votes.** Absences and abstentions are filled with that roll call's average yea rate, a standard choice in spatial voting models.
3. **PCA.** The matrix is centered and decomposed with SVD to find the main directions of disagreement.
4. **Validation.** A logistic regression with 5-fold cross-validation predicts each member's party from their first *k* coordinates. Silhouette, Calinski-Harabasz and Davies-Bouldin scores measure how cleanly parties cluster.

Every chamber also has interactive 3D, 2D and scree plots in [`output/figures`](output/figures), and [`webpage/index.html`](webpage/index.html) bundles them into a single browsable page.

## Data

Votes come from each legislature's official open data source: Voteview and GovTrack for the US, OurCommons for Canada, the UK Parliament CommonsVotes API, Assemblée Nationale open data, Abgeordnetenwatch for Germany, Riksdagens öppna data, the Folketinget OData API, Eduskunta open data, Dados Abertos da Câmara for Brazil, HCDN for Argentina and the Senado de Chile.

## Stack

Python, NumPy, pandas, scikit-learn, Plotly, Matplotlib
