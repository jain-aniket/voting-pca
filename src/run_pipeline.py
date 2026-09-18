"""
Pipeline orchestrator: Instantiates and executes CountryAnalysis for all 11 countries.
Generates:
- 2D interactive Plotly figures (output/figures/{id}_pca_2d.html)
- 3D interactive Plotly figures for ALL 11 countries (output/figures/{id}_pca_3d.html)
- Scree & Cumulative variance plots (output/figures/{id}_scree_plot.html)
- Static publication-grade PNGs (output/figures/{id}_pca_2d.png, {id}_pca_3d.png, {id}_scree_plot.png)
- Unified metrics JSONs (output/tables/{id}_metrics.json)
"""

import os
import sys
import json
import pandas as pd

from framework import CountryAnalysis

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
FIG_DIR = os.path.join(BASE_DIR, "output", "figures")
TAB_DIR = os.path.join(BASE_DIR, "output", "tables")


def get_country_configs():
    return [
        # 1. United States (Multi-Year 116th Congress)
        {
            'country_id': 'us_multiyear',
            'country_name': 'United States (Multi-Year 2019-2020)',
            'parliament_name': 'House of Representatives (116th Congress)',
            'system_type': 'Two-Party Presidential',
            'raw_data_file': os.path.join(DATA_DIR, 'us_votes_multiyear.csv'),
            'party_colors': {
                'Democrat': '#1F77B4',
                'Republican': '#D62728',
                'Independent': '#2CA02C',
                'Other': '#7F7F7F'
            },
            'min_votes_per_mp': 20,
            'party_mapping': {}
        },
        # 2. Canada
        {
            'country_id': 'canada',
            'country_name': 'Canada',
            'parliament_name': 'House of Commons (44th Parliament)',
            'system_type': 'Westminster Multi-Party',
            'raw_data_file': os.path.join(DATA_DIR, 'canada_votes_raw.csv'),
            'party_colors': {
                'Liberal': '#D71920',
                'Conservative': '#1A4782',
                'Bloc Québécois': '#0088CE',
                'NDP': '#F58220',
                'Green Party': '#3D9B35',
                'Independent': '#7F7F7F'
            },
            'min_votes_per_mp': 10,
            'party_mapping': {}
        },
        # 3. United Kingdom
        {
            'country_id': 'uk',
            'country_name': 'United Kingdom',
            'parliament_name': 'House of Commons (Recent Sessions)',
            'system_type': 'Westminster Two-and-a-Half Party',
            'raw_data_file': os.path.join(DATA_DIR, 'uk_votes_raw.csv'),
            'party_colors': {
                'Labour': '#E4003B',
                'Conservative': '#0087DC',
                'Liberal Democrat': '#FAA61A',
                'Scottish National Party': '#FDF38E',
                'Green': '#6AB023',
                'Democratic Unionist Party': '#D46A4C',
                'Reform UK': '#12B6CF',
                'Independent': '#7F7F7F'
            },
            'min_votes_per_mp': 5,
            'party_mapping': {}
        },
        # 4. France
        {
            'country_id': 'france',
            'country_name': 'France',
            'parliament_name': 'Assemblée Nationale (15th Legislature)',
            'system_type': 'Semi-Presidential Multi-Party',
            'raw_data_file': os.path.join(DATA_DIR, 'france_votes_raw.csv'),
            'party_colors': {
                'LREM / Renaissance': '#FFB400',
                'Les Républicains (LR)': '#0066CC',
                'MoDem': '#E6550D',
                'Socialistes (SOC)': '#E4032E',
                'La France Insoumise (LFI)': '#CC0000',
                'Gauche Démocrate et Républicaine (GDR)': '#990000',
                'UDI et Indépendants': '#009999',
                'Agir Ensemble': '#00AEEF',
                'Libertés et Territoires (LT)': '#9B59B6',
                'Non Inscrits (NI)': '#7F7F7F'
            },
            'min_votes_per_mp': 5,
            'party_mapping': {
                'PO774834': 'MoDem',
                'PO730946': 'Socialistes (SOC)',
                'PO744425': 'UDI et Indépendants',
                'PO730952': 'UDI et Indépendants',
                'PO767217': 'Agir Ensemble',
                'PO771789': 'Agir Ensemble',
                'PO765636': 'Socialistes (SOC)'
            }
        },
        # 5. Germany
        {
            'country_id': 'germany',
            'country_name': 'Germany',
            'parliament_name': 'Bundestag (20th Legislative Period 2021–2025)',
            'system_type': 'Parliamentary Coalition Multi-Party',
            'raw_data_file': os.path.join(DATA_DIR, 'germany_votes_raw.csv'),
            'party_colors': {
                'CDU/CSU': '#111111',
                'SPD': '#E3000F',
                'Bündnis 90/Die Grünen': '#409A3C',
                'AfD': '#009EE0',
                'FDP': '#FFED00',
                'Die Linke': '#BE3075',
                'BSW': '#FF8000',
                'fraktionslos': '#7F7F7F'
            },
            'min_votes_per_mp': 5,
            'party_mapping': {}
        },
        # 6. Sweden
        {
            'country_id': 'sweden',
            'country_name': 'Sweden',
            'parliament_name': 'Riksdagen (2022/2023 Session)',
            'system_type': 'Nordic Proportional Multi-Party (Bloc Politics)',
            'raw_data_file': os.path.join(DATA_DIR, 'sweden_votes_raw.csv'),
            'party_colors': {
                'Socialdemokraterna (S)': '#E8112D',
                'Moderaterna (M)': '#019CDB',
                'Sverigedemokraterna (SD)': '#DDDD00',
                'Centerpartiet (C)': '#009933',
                'Vänsterpartiet (V)': '#DA291C',
                'Kristdemokraterna (KD)': '#005EA1',
                'Miljöpartiet (MP)': '#53A045',
                'Liberalerna (L)': '#006AB3',
                'Partilös / Independent': '#7F7F7F'
            },
            'min_votes_per_mp': 10,
            'party_mapping': {}
        },
        # 7. Denmark
        {
            'country_id': 'denmark',
            'country_name': 'Denmark',
            'parliament_name': 'Folketinget (80 Afstemninger Session)',
            'system_type': 'Nordic Consensus Multi-Party',
            'raw_data_file': os.path.join(DATA_DIR, 'denmark_votes_raw.csv'),
            'party_colors': {
                'Socialdemokratiet': '#A82724',
                'Venstre': '#254263',
                'Socialistisk Folkeparti': '#E05A47',
                'Danmarksdemokraterne': '#5D7C89',
                'Dansk Folkeparti': '#E5AC26',
                'Det Konservative Folkeparti': '#00583C',
                'Enhedslisten': '#E4003A',
                'Radikale Venstre': '#733280',
                'Liberal Alliance': '#3399FF',
                'Moderaterne': '#800080',
                'Uden for folketingsgrupperne': '#7F7F7F',
                'Independent': '#7F7F7F'
            },
            'min_votes_per_mp': 10,
            'party_mapping': {}
        },
        # 8. Finland
        {
            'country_id': 'finland',
            'country_name': 'Finland',
            'parliament_name': 'Eduskunta (76 Äänestykset Session)',
            'system_type': 'Nordic Open-List Multi-Party',
            'raw_data_file': os.path.join(DATA_DIR, 'finland_votes_raw.csv'),
            'party_colors': {
                'Social Democratic Party (SDP)': '#E11931',
                'Centre Party (Kesk)': '#01843A',
                'National Coalition Party (Kok)': '#003580',
                'Left Alliance (Vas)': '#BF1E24',
                "Swedish People's Party (RKP)": '#FFE600',
                'Green League (Vihr)': '#61BF1A',
                'Christian Democrats (KD)': '#18359B',
                'Finns Party (PS)': '#FFB703',
                'Independent': '#7F7F7F'
            },
            'min_votes_per_mp': 10,
            'party_mapping': {}
        },
        # 9. Brazil
        {
            'country_id': 'brazil',
            'country_name': 'Brazil',
            'parliament_name': 'Câmara dos Deputados (57th Legislature 2023)',
            'system_type': 'Coalition Presidentialism (Fragmented)',
            'raw_data_file': os.path.join(DATA_DIR, 'brazil_votes_raw.csv'),
            'party_colors': {
                'PL': '#1A3B8B',
                'PT': '#CC0000',
                'UNIÃO': '#009E60',
                'PP': '#00529F',
                'MDB': '#008000',
                'PSD': '#F37021',
                'REPUBLICANOS': '#1B4D89',
                'PDT': '#B22222',
                'PSB': '#E31B23',
                'PSDB': '#0080FF',
                'PODE': '#20B2AA',
                'PSOL': '#FFD700',
                'Sem Partido': '#7F7F7F'
            },
            'min_votes_per_mp': 10,
            'party_mapping': {}
        },
        # 10. Argentina
        {
            'country_id': 'argentina',
            'country_name': 'Argentina',
            'parliament_name': 'Cámara de Diputados (Período 137)',
            'system_type': 'Bipolar Coalitional Presidentialism',
            'raw_data_file': os.path.join(DATA_DIR, 'argentina_votes_raw.csv'),
            'party_colors': {
                'Frente para la Victoria (FPV-PJ)': '#00A0E3',
                'Propuesta Republicana (PRO)': '#FFE600',
                'Unión Cívica Radical (UCR)': '#CC0000',
                'Partido Justicialista': '#004080',
                'Federal Unidos por una Nueva Argentina': '#FF8C00',
                'Coalición Cívica ARI': '#2CA02C',
                'Córdoba Federal': '#7B68EE',
                'Frente de la Concordia Misionero': '#00CED1',
                'Frente Cívico por Santiago': '#FF1493',
                'Sin Bloque': '#7F7F7F'
            },
            'min_votes_per_mp': 10,
            'party_mapping': {
                'Frente CÃ­vico por Santiago': 'Frente Cívico por Santiago',
                'Frente de Todos': 'Frente para la Victoria (FPV-PJ)'
            }
        },
        # 11. Chile
        {
            'country_id': 'chile',
            'country_name': 'Chile',
            'parliament_name': 'Senado de Chile (67 Boletines, 174 Roll Calls)',
            'system_type': 'Coalitional Bicameral Presidentialism',
            'raw_data_file': os.path.join(DATA_DIR, 'chile_votes_raw.csv'),
            'party_colors': {
                'Unión Demócrata Independiente (UDI)': '#003399',
                'Renovación Nacional (RN)': '#0066CC',
                'Partido Demócrata Cristiano (PDC)': '#009933',
                'Partido Por la Democracia (PPD)': '#E05A47',
                'Partido Socialista (PS)': '#CC0000',
                'Evópoli': '#FF8000',
                'Partido Republicano / Ind': '#800000',
                'Frente Amplio (RD)': '#990099',
                'FREVS / Ind': '#2CA02C',
                'Amplitud / Chile Vamos': '#FFCC00',
                'Movimiento Amplio Social (MAS)': '#990000',
                'Independiente': '#7F7F7F'
            },
            'min_votes_per_mp': 10,
            'party_mapping': {}
        }
    ]


def run_all():
    os.makedirs(FIG_DIR, exist_ok=True)
    os.makedirs(TAB_DIR, exist_ok=True)

    configs = get_country_configs()
    all_metrics = []

    print("=" * 80)
    print(f" EXECUTING OOP PCA PIPELINE ACROSS {len(configs)} COUNTRIES")
    print("=" * 80)

    for cfg in configs:
        try:
            analysis = CountryAnalysis(**cfg)
            analysis.run_full_pipeline(FIG_DIR, TAB_DIR)
            all_metrics.append(analysis.metrics)
        except Exception as e:
            print(f"❌ Error analyzing {cfg['country_name']}: {e}")
            import traceback
            traceback.print_exc()

    # Save consolidated metrics summary
    summary_path = os.path.join(TAB_DIR, "all_countries_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(all_metrics, f, indent=2)

    print("\n" + "=" * 80)
    print(f" ALL {len(all_metrics)} COUNTRIES PROCESSED SUCCESSFULLY!")
    print(f" Summary saved to: {summary_path}")
    print("=" * 80)


if __name__ == "__main__":
    run_all()
