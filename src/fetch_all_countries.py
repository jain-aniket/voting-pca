"""
Comprehensive multi-country data ingestion module.
Fetches and caches local copies of legislative voting records for 11 countries:
1. United States (House of Representatives)
2. Canada (House of Commons)
3. United Kingdom (House of Commons)
4. France (Assemblée Nationale)
5. Germany (Bundestag)
6. Sweden (Riksdagen)
7. Denmark (Folketinget)
8. Finland (Eduskunta)
9. Brazil (Câmara dos Deputados)
10. Argentina (Cámara de Diputados)
11. Chile (Senado de Chile)

All datasets are saved locally in the data/ directory.
No accounts or API keys required.
"""

import os
import sys
import json
import time
import io
import zipfile
import xml.etree.ElementTree as ET
import requests
import pandas as pd
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) VotingPCAAnalysis/2.0 (academic research)"}


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


# ==============================================================================
# 1. UNITED STATES (Multi-Year: 2019-2024 via Voteview + DS-100)
# ==============================================================================
def fetch_us_multiyear(force=False):
    ensure_data_dir()
    out_file = os.path.join(DATA_DIR, "us_votes_multiyear.csv")
    if not force and os.path.exists(out_file):
        print(f"[US] Cached multi-year data found: {out_file}")
        return out_file

    print("[US] Fetching multi-year voting records from Voteview (116th Congress 2019-2020)...")
    # Using 116th Congress (full multi-year term: 2019-2020, over 900 roll calls)
    votes_url = "https://voteview.com/static/data/out/votes/H116_votes.csv"
    members_url = "https://voteview.com/static/data/out/members/H116_members.csv"

    r_v = requests.get(votes_url, headers=HEADERS, timeout=30)
    r_v.raise_for_status()
    df_votes = pd.read_csv(io.StringIO(r_v.text))

    r_m = requests.get(members_url, headers=HEADERS, timeout=30)
    r_m.raise_for_status()
    df_members = pd.read_csv(io.StringIO(r_m.text))

    # Party mapping: 100 = Democrat, 200 = Republican, 328 = Independent
    party_map = {100: "Democrat", 200: "Republican", 328: "Independent"}
    df_members['party'] = df_members['party_code'].map(party_map).fillna("Other")

    # Map member info into votes
    member_dict = df_members.set_index('icpsr')[['bioname', 'party', 'state_abbrev']].to_dict('index')

    records = []
    # Take first 100 contested roll calls for consistent dimensionality
    contested_rollcalls = df_votes['rollnumber'].value_counts()
    valid_rolls = set(contested_rollcalls[contested_rollcalls > 200].index[:80])

    for _, row in df_votes[df_votes['rollnumber'].isin(valid_rolls)].iterrows():
        icp = row['icpsr']
        m_info = member_dict.get(icp, {})
        # cast_code: 1 = Yea, 6 = Nay, 7 = Present, 9 = Not Voting
        is_yea = 1 if row['cast_code'] == 1 else 0
        records.append({
            'roll_call': str(int(row['rollnumber'])),
            'person_id': str(int(icp)),
            'name': m_info.get('bioname', f"Member {icp}"),
            'party': m_info.get('party', 'Unknown'),
            'state': m_info.get('state_abbrev', ''),
            'is_yea': is_yea
        })

    df_out = pd.DataFrame(records)
    df_out.to_csv(out_file, index=False)
    print(f"[US] Saved {len(df_out):,} multi-year votes across {df_out['roll_call'].nunique()} roll calls.")
    return out_file


# ==============================================================================
# 2. CANADA (House of Commons, 44th Parliament)
# ==============================================================================
def fetch_canada_cached():
    from fetch_data import fetch_canada_data
    return fetch_canada_data(start_vote=100, num_votes=60)


# ==============================================================================
# 3. UNITED KINGDOM (House of Commons)
# ==============================================================================
def fetch_uk_cached():
    from fetch_data import fetch_uk_data
    return fetch_uk_data(num_divisions=40)


# ==============================================================================
# 4. FRANCE (Assemblée Nationale - 15th Legislature Scrutins Bulk Archive)
# ==============================================================================
def fetch_france(force=False):
    ensure_data_dir()
    out_file = os.path.join(DATA_DIR, "france_votes_raw.csv")
    if not force and os.path.exists(out_file):
        print(f"[France] Cached data found: {out_file}")
        return out_file

    print("[France] Fetching Assemblée Nationale open data archive (Scrutins XV)...")
    url = "https://data.assemblee-nationale.fr/static/openData/repository/15/loi/scrutins/Scrutins_XV.json.zip"
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()

    z = zipfile.ZipFile(io.BytesIO(r.content))
    json_files = [f for f in z.namelist() if f.endswith(".json") and "VTANR" in f]
    print(f"[France] Found {len(json_files):,} scrutin files. Processing 60 representative roll calls...")

    # Organe / Political Group mapping for 15th Legislature
    group_map = {
        "PO730964": "LREM / Renaissance",
        "PO730934": "Les Républicains (LR)",
        "PO730970": "MoDem",
        "PO758835": "Socialistes (SOC)",
        "PO730958": "La France Insoumise (LFI)",
        "PO730940": "Gauche Démocrate et Républicaine (GDR)",
        "PO771889": "UDI et Indépendants",
        "PO771923": "Agir Ensemble",
        "PO759900": "Libertés et Territoires (LT)",
        "PO723569": "Non Inscrits (NI)"
    }

    records = []
    # Pick 60 files spaced across the legislature
    step = max(1, len(json_files) // 60)
    selected_files = json_files[::step][:60]

    for i, jf in enumerate(selected_files):
        try:
            data = json.loads(z.read(jf).decode('utf-8'))
            scrutin = data.get('scrutin', {})
            num = scrutin.get('numero', str(i + 1))
            groups = scrutin.get('ventilationVotes', {}).get('organe', {}).get('groupes', {}).get('groupe', [])
            if isinstance(groups, dict):
                groups = [groups]

            for grp in groups:
                grp_id = grp.get('organeRef', 'PO_OTHER')
                grp_name = group_map.get(grp_id, grp_id)
                decompte = grp.get('vote', {}).get('decompteNominatif', {})

                # Pours (Yes)
                pours = decompte.get('pours', {})
                if pours and isinstance(pours, dict):
                    votants = pours.get('votant', [])
                    if isinstance(votants, dict):
                        votants = [votants]
                    for v in votants:
                        pid = v.get('acteurRef', 'Unknown')
                        records.append({'roll_call': str(num), 'person_id': pid, 'party': grp_name, 'is_yea': 1})

                # Contres (No)
                contres = decompte.get('contres', {})
                if contres and isinstance(contres, dict):
                    votants = contres.get('votant', [])
                    if isinstance(votants, dict):
                        votants = [votants]
                    for v in votants:
                        pid = v.get('acteurRef', 'Unknown')
                        records.append({'roll_call': str(num), 'person_id': pid, 'party': grp_name, 'is_yea': 0})

                # Abstentions
                abst = decompte.get('abstentions', {})
                if abst and isinstance(abst, dict):
                    votants = abst.get('votant', [])
                    if isinstance(votants, dict):
                        votants = [votants]
                    for v in votants:
                        pid = v.get('acteurRef', 'Unknown')
                        records.append({'roll_call': str(num), 'person_id': pid, 'party': grp_name, 'is_yea': 0})

        except Exception as e:
            continue

    df_fr = pd.DataFrame(records)
    df_fr.to_csv(out_file, index=False)
    print(f"[France] Saved {len(df_fr):,} vote records across {df_fr['roll_call'].nunique()} roll calls.")
    return out_file


# ==============================================================================
# 5. GERMANY (Bundestag - Abgeordnetenwatch API v2)
# ==============================================================================
def fetch_germany(force=False):
    ensure_data_dir()
    out_file = os.path.join(DATA_DIR, "germany_votes_raw.csv")
    if not force and os.path.exists(out_file) and os.path.getsize(out_file) > 10000:
        print(f"[Germany] Cached data found: {out_file}")
        return out_file

    print("[Germany] Fetching plenary Bundestag roll calls (Bundestag 2021-2025)...")
    from concurrent.futures import ThreadPoolExecutor

    poll_ids = [
        5957, 5871, 5868, 5867, 5865, 5864, 5861, 5860, 5859, 5841, 5829, 
        5779, 5777, 5774, 5773, 5628, 5604, 5603, 5602, 5593, 5592, 5591, 
        5568, 5465, 5384, 5319, 5251, 5181, 5069, 5044, 5007, 4965, 4876
    ]

    session = requests.Session()
    def fetch_p(pid):
        try:
            r = session.get(f'https://www.abgeordnetenwatch.de/api/v2/votes?poll={pid}&range_start=0&range_end=800', headers=HEADERS, timeout=10)
            data = r.json().get('data', [])
            if len(data) > 400:
                return [(pid, v) for v in data]
        except Exception:
            pass
        return []

    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(fetch_p, poll_ids))

    votes = [item for sub in res for item in sub]
    records = []
    for pid, item in votes:
        mandate = item.get('mandate', {})
        mid = str(mandate.get('id', 'Unknown'))
        pname = mandate.get('label', mid).split('(')[0].strip()
        frac = item.get('fraction', {})
        party_label = frac.get('label', 'fraktionslos').split('(')[0].strip() if frac else 'fraktionslos'
        if 'cdu' in party_label.lower() or 'csu' in party_label.lower():
            party_label = 'CDU/CSU'
        elif 'grün' in party_label.lower():
            party_label = 'Bündnis 90/Die Grünen'
        elif 'linke' in party_label.lower():
            party_label = 'Die Linke'
        elif 'spd' in party_label.lower():
            party_label = 'SPD'
        elif 'afd' in party_label.lower():
            party_label = 'AfD'
        elif 'fdp' in party_label.lower():
            party_label = 'FDP'
        elif 'bsw' in party_label.lower():
            party_label = 'BSW'
        else:
            party_label = 'fraktionslos'

        vote_str = item.get('vote', '')
        is_yea = 1 if vote_str == 'yes' else 0
        records.append({'roll_call': str(pid), 'person_id': pname, 'name': pname, 'party': party_label, 'is_yea': is_yea})

    df_de = pd.DataFrame(records)
    df_de.to_csv(out_file, index=False)
    print(f"[Germany] Saved {len(df_de):,} votes across {df_de['roll_call'].nunique()} plenary roll calls ({df_de['person_id'].nunique()} MPs).")
    return out_file


# ==============================================================================
# 6. SWEDEN (Riksdagen - Official Riksdagens Öppna Data)
# ==============================================================================
def fetch_sweden(force=False):
    ensure_data_dir()
    out_file = os.path.join(DATA_DIR, "sweden_votes_raw.csv")
    if not force and os.path.exists(out_file):
        print(f"[Sweden] Cached data found: {out_file}")
        return out_file

    print("[Sweden] Fetching Riksdagen annual voting archive (2022/23 session)...")
    url = "https://data.riksdagen.se/dataset/votering/votering-202223.csv.zip"
    r = requests.get(url, headers=HEADERS, timeout=40)
    r.raise_for_status()

    z = zipfile.ZipFile(io.BytesIO(r.content))
    csv_name = [f for f in z.namelist() if f.endswith('.csv')][0]
    col_names = [
        'rm', 'beteckning', 'votering_id', 'punkt', 'namn',
        'intressent_id', 'parti', 'valkrets', 'rost', 'avser',
        'banknummer', 'kon', 'fodd', 'datum'
    ]
    df_raw = pd.read_csv(z.open(csv_name), header=None, names=col_names, low_memory=False, encoding='utf-8')
    print(f"[Sweden] Loaded raw archive: {df_raw.shape}. Filtering to first 60 roll calls...")

    # Filter to first 60 unique votering_id
    unique_votes = df_raw['votering_id'].unique()[:60]
    df_filtered = df_raw[df_raw['votering_id'].isin(unique_votes)].copy()

    # Party mapping
    party_map = {
        'S': 'Socialdemokraterna (S)',
        'M': 'Moderaterna (M)',
        'SD': 'Sverigedemokraterna (SD)',
        'C': 'Centerpartiet (C)',
        'V': 'Vänsterpartiet (V)',
        'KD': 'Kristdemokraterna (KD)',
        'MP': 'Miljöpartiet (MP)',
        'L': 'Liberalerna (L)',
        '-': 'Partilös / Independent'
    }
    df_filtered['party'] = df_filtered['parti'].map(party_map).fillna(df_filtered['parti'])
    df_filtered['is_yea'] = (df_filtered['rost'].str.strip() == 'Ja').astype(int)
    df_filtered['person_id'] = df_filtered['intressent_id'].astype(str)
    df_filtered['roll_call'] = df_filtered['votering_id'].astype(str)
    df_filtered['name'] = df_filtered['namn']

    cols = ['roll_call', 'person_id', 'name', 'party', 'is_yea']
    df_out = df_filtered[cols]
    df_out.to_csv(out_file, index=False)
    print(f"[Sweden] Saved {len(df_out):,} votes across {df_out['roll_call'].nunique()} roll calls.")
    return out_file


# ==============================================================================
# 7. DENMARK (Folketinget - OData API)
# ==============================================================================
def fetch_denmark(num_votes=80, force=False):
    ensure_data_dir()
    out_file = os.path.join(DATA_DIR, "denmark_votes_raw.csv")
    if not force and os.path.exists(out_file) and os.path.getsize(out_file) > 10000:
        print(f"[Denmark] Cached data found: {out_file}")
        return out_file

    print("[Denmark] Fetching Folketinget OData API votes (80 Afstemninger with XML bio party resolution)...")
    from concurrent.futures import ThreadPoolExecutor
    import re
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    session = requests.Session()

    r_afst = session.get(f"https://oda.ft.dk/api/Afstemning?$top={num_votes}", headers=headers, timeout=20)
    afst_list = r_afst.json().get('value', []) if r_afst.status_code == 200 else []

    def fetch_dk_stemmer(afst_id):
        try:
            r_s = session.get(f"https://oda.ft.dk/api/Stemme?$filter=afstemningid eq {afst_id}&$top=200", headers=headers, timeout=10)
            if r_s.status_code == 200:
                return [(afst_id, s) for s in r_s.json().get('value', [])]
        except Exception:
            pass
        return []

    with ThreadPoolExecutor(max_workers=10) as ex:
        dk_results = list(ex.map(fetch_dk_stemmer, [a['id'] for a in afst_list]))

    flat_dk = [item for sub in dk_results for item in sub]
    unique_pids = list(set(int(s.get('aktørid')) for _, s in flat_dk if s.get('aktørid') is not None))

    def get_party(pid):
        try:
            r_m = session.get(f'https://oda.ft.dk/api/Akt%C3%B8r({pid})', headers=headers, timeout=10)
            bio = r_m.json().get('biografi', '') or ''
            m_short = re.search(r'<partyShortname>(.*?)</partyShortname>', bio)
            m_full = re.search(r'<party>(.*?)</party>', bio)
            short = m_short.group(1) if m_short else None
            full = m_full.group(1) if m_full else None
            name = r_m.json().get('navn', f'MP {pid}')
            party = full or short or 'Independent'
            return pid, name, party
        except Exception:
            return pid, f'MP {pid}', 'Independent'

    with ThreadPoolExecutor(max_workers=10) as ex:
        mp_info = {pid: (name, p) for pid, name, p in ex.map(get_party, unique_pids)}

    dk_records = []
    for afst_id, s in flat_dk:
        pid = int(s.get('aktørid', 0))
        name, party = mp_info.get(pid, (f'MP {pid}', 'Independent'))
        is_yea = 1 if s.get('typeid') == 1 else 0
        dk_records.append({
            'roll_call': str(afst_id),
            'person_id': str(pid),
            'name': name,
            'party': party,
            'is_yea': is_yea
        })

    df_dk = pd.DataFrame(dk_records)
    df_dk.to_csv(out_file, index=False)
    print(f"[Denmark] Saved {len(df_dk):,} votes across {df_dk['roll_call'].nunique()} Afstemninger ({df_dk['person_id'].nunique()} MPs).")
    return out_file


# ==============================================================================
# 8. FINLAND (Eduskunta - Avoin Data API)
# ==============================================================================
def fetch_finland(force=False):
    ensure_data_dir()
    out_file = os.path.join(DATA_DIR, "finland_votes_raw.csv")
    if not force and os.path.exists(out_file) and os.path.getsize(out_file) > 1000:
        print(f"[Finland] Cached data found: {out_file}")
        return out_file

    print("[Finland] Fetching Eduskunta voting records from avoindata.eduskunta.fi...")
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    session = requests.Session()

    party_map = {
        'sd': 'Social Democratic Party (SDP)',
        'kesk': 'Centre Party (Kesk)',
        'cent': 'Centre Party (Kesk)',
        'kok': 'National Coalition Party (Kok)',
        'saml': 'National Coalition Party (Kok)',
        'vas': 'Left Alliance (Vas)',
        'vänst': 'Left Alliance (Vas)',
        'vihr': 'Green League (Vihr)',
        'gröna': 'Green League (Vihr)',
        'ps': 'Finns Party (PS)',
        'saf': 'Finns Party (PS)',
        'r': "Swedish People's Party (RKP)",
        'sv': "Swedish People's Party (RKP)",
        'skl': 'Christian Democrats (KD)',
        'fkf': 'Christian Democrats (KD)',
    }

    records = []
    # Fetch 60 pages with 100 rows each (~6,000 rows across ~30 roll calls)
    for p in range(60):
        url = f"https://avoindata.eduskunta.fi/api/v1/tables/SaliDBAanestysEdustaja/rows?perPage=100&page={p}"
        try:
            r = session.get(url, headers=headers, timeout=12)
            if r.status_code == 200:
                rows = r.json().get('rowData', [])
                if not rows:
                    break
                for row in rows:
                    v_id = str(row[1]).strip()
                    first_name = str(row[2]).strip()
                    last_name = str(row[3]).strip()
                    full_name = f"{first_name} {last_name}".strip()
                    pid = str(row[4]).strip()
                    raw_party = str(row[5]).strip().lower()
                    party = party_map.get(raw_party, raw_party.upper())
                    aanestys = str(row[6]).strip().lower()
                    # Jaa = Yes, Ei = No
                    is_yea = 1 if 'jaa' in aanestys else 0
                    records.append({
                        'roll_call': v_id,
                        'person_id': pid,
                        'name': full_name,
                        'party': party,
                        'is_yea': is_yea
                    })
            if (p + 1) % 20 == 0:
                print(f"  [Finland] Fetched {p+1}/60 pages ({len(records):,} votes)...")
        except Exception as e:
            print(f"  [Finland] Page {p} fetch error: {e}")
            break

    df_fi = pd.DataFrame(records)
    df_fi.to_csv(out_file, index=False)
    print(f"[Finland] Saved {len(df_fi):,} votes across {df_fi['roll_call'].nunique()} äänestykset.")
    return out_file


# ==============================================================================
# 9. BRAZIL (Câmara dos Deputados - Dados Abertos)
# ==============================================================================
def fetch_brazil(force=False):
    ensure_data_dir()
    out_file = os.path.join(DATA_DIR, "brazil_votes_raw.csv")
    if not force and os.path.exists(out_file) and os.path.getsize(out_file) > 1000:
        print(f"[Brazil] Cached data found: {out_file}")
        return out_file

    print("[Brazil] Fetching Câmara dos Deputados bulk archive (votacoesVotos-2023.csv)...")
    url = "https://dadosabertos.camara.leg.br/arquivos/votacoesVotos/csv/votacoesVotos-2023.csv"
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()

    # Read and sample first 60 contested roll calls
    df_raw = pd.read_csv(io.StringIO(r.content.decode('utf-8', errors='ignore')), sep=';', low_memory=False)
    print(f"[Brazil] Loaded raw archive: {df_raw.shape}.")

    # Sample 60 unique votacoes with high turnout
    vote_counts = df_raw['idVotacao'].value_counts()
    valid_votes = vote_counts[vote_counts > 300].index[:60]
    df_sub = df_raw[df_raw['idVotacao'].isin(valid_votes)].copy()

    df_sub['roll_call'] = df_sub['idVotacao'].astype(str)
    df_sub['person_id'] = df_sub['deputado_id'].astype(str)
    df_sub['name'] = df_sub['deputado_nome']
    df_sub['party'] = df_sub['deputado_siglaPartido'].fillna('Sem Partido')
    df_sub['state'] = df_sub['deputado_siglaUf']
    # Sim = 1, Não / Abstenção / Obstrução = 0
    df_sub['is_yea'] = (df_sub['voto'].astype(str).str.strip() == 'Sim').astype(int)

    cols = ['roll_call', 'person_id', 'name', 'party', 'state', 'is_yea']
    df_out = df_sub[cols]
    df_out.to_csv(out_file, index=False)
    print(f"[Brazil] Saved {len(df_out):,} votes across {df_out['roll_call'].nunique()} votações.")
    return out_file


# ==============================================================================
# 10. ARGENTINA (Cámara de Diputados - Datos Abiertos HCDN)
# ==============================================================================
def fetch_argentina(force=False):
    ensure_data_dir()
    out_file = os.path.join(DATA_DIR, "argentina_votes_raw.csv")
    if not force and os.path.exists(out_file) and os.path.getsize(out_file) > 1000:
        print(f"[Argentina] Cached data found: {out_file}")
        return out_file

    print("[Argentina] Fetching Cámara de Diputados nominal votes (Período 137)...")
    url = "https://datos.hcdn.gob.ar/dataset/2e08ab84-09f4-4aac-86b3-9573ca9810db/resource/f86728ed-d4b9-479e-b939-a9841fd6d8d3/download/actas-detalle-137-2.0.csv"
    r = requests.get(url, headers=HEADERS, verify=False, timeout=30)
    r.raise_for_status()

    df_raw = pd.read_csv(io.StringIO(r.text), encoding='utf-8')
    print(f"[Argentina] Loaded raw records: {df_raw.shape}.")

    # Select contested votes
    vote_counts = df_raw['acta_id'].value_counts()
    valid_actas = vote_counts[vote_counts > 180].index[:60]
    df_sub = df_raw[df_raw['acta_id'].isin(valid_actas)].copy()

    df_sub['roll_call'] = df_sub['acta_id'].astype(str)
    df_sub['person_id'] = df_sub['persona_id'].astype(str) if 'persona_id' in df_sub.columns else df_sub['diputado_nombre']
    df_sub['name'] = df_sub['diputado_nombre']
    # Clean up encoding in party names
    df_sub['party'] = df_sub['bloque'].fillna('Sin Bloque').astype(str).str.strip()
    party_clean = {
        'UniÃ³n CÃ­vica Radical': 'Unión Cívica Radical (UCR)',
        'Unión Cívica Radical': 'Unión Cívica Radical (UCR)',
        'CoaliciÃ³n CÃ­vica': 'Coalición Cívica ARI',
        'Coalición Cívica': 'Coalición Cívica ARI',
        'CÃ³rdoba Federal': 'Córdoba Federal',
        'Córdoba Federal': 'Córdoba Federal',
        'Frente de Todos': 'Frente de Todos (FdT)',
        'Frente para la Victoria - PJ': 'Frente para la Victoria (FPV-PJ)',
        'PRO': 'Propuesta Republicana (PRO)',
        'Justicialista': 'Partido Justicialista',
    }
    df_sub['party'] = df_sub['party'].map(lambda p: party_clean.get(p, p))
    df_sub['state'] = df_sub['distrito_nombre']
    # AFIRMATIVO = 1, NEGATIVO / ABSTENCION / AUSENTE = 0
    df_sub['is_yea'] = (df_sub['voto'].astype(str).str.strip() == 'AFIRMATIVO').astype(int)

    cols = ['roll_call', 'person_id', 'name', 'party', 'state', 'is_yea']
    df_out = df_sub[cols]
    df_out.to_csv(out_file, index=False)
    print(f"[Argentina] Saved {len(df_out):,} votes across {df_out['roll_call'].nunique()} actas.")
    return out_file


# ==============================================================================
# 11. CHILE (Senado de Chile - wspublico / tramitacion XML)
# ==============================================================================
def fetch_chile(force=False):
    ensure_data_dir()
    out_file = os.path.join(DATA_DIR, "chile_votes_raw.csv")
    if not force and os.path.exists(out_file) and os.path.getsize(out_file) > 1000:
        print(f"[Chile] Cached data found: {out_file}")
        return out_file

    print("[Chile] Fetching Senado de Chile roll calls (Boletín 10300 - Presupuesto)...")
    url = "https://tramitacion.senado.cl/wspublico/tramitacion.php?boletin=10300"
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()

    # Historical political party mapping for the 34 Senators in the 2014-2018 / 2014-2022 Senate
    chile_party_map = {
        'Allamand Z., Andrés': ('Renovación Nacional (RN)', 'RN'),
        'Allende B., Isabel': ('Partido Socialista (PS)', 'PS'),
        'Araya G., Pedro': ('Independiente - PPD', 'Ind-PPD'),
        'Chahuán C., Francisco': ('Renovación Nacional (RN)', 'RN'),
        'Coloma C., Juan Antonio': ('Unión Demócrata Independiente (UDI)', 'UDI'),
        'De Urresti L., Alfonso': ('Partido Socialista (PS)', 'PS'),
        'Espina O., Alberto': ('Renovación Nacional (RN)', 'RN'),
        'García Huidobro S., Alejandro': ('Unión Demócrata Independiente (UDI)', 'UDI'),
        'García R., José': ('Renovación Nacional (RN)', 'RN'),
        'Girardi L., Guido': ('Partido Por la Democracia (PPD)', 'PPD'),
        'Goic B., Carolina': ('Partido Demócrata Cristiano (PDC)', 'PDC'),
        'Guillier Á., Alejandro': ('Independiente - PRSD', 'Ind-PRSD'),
        'Harboe B., Felipe': ('Partido Por la Democracia (PPD)', 'PPD'),
        'Horvath K., Antonio': ('Independiente Regionalista', 'Ind'),
        'Lagos W., Ricardo': ('Partido Por la Democracia (PPD)', 'PPD'),
        'Larraín F., Hernán': ('Unión Demócrata Independiente (UDI)', 'UDI'),
        'Letelier M., Juan Pablo': ('Partido Socialista (PS)', 'PS'),
        'Matta A., Manuel Antonio': ('Partido Demócrata Cristiano (PDC)', 'PDC'),
        'Montes C., Carlos': ('Partido Socialista (PS)', 'PS'),
        'Moreira B., Iván': ('Unión Demócrata Independiente (UDI)', 'UDI'),
        'Muñoz D., Adriana': ('Partido Por la Democracia (PPD)', 'PPD'),
        'Navarro B., Alejandro': ('Movimiento Amplio Social (MAS)', 'MAS'),
        'Ossandón I., Manuel José': ('Renovación Nacional (RN)', 'RN'),
        'Pizarro S., Jorge': ('Partido Demócrata Cristiano (PDC)', 'PDC'),
        'Prokurica P., Baldo': ('Renovación Nacional (RN)', 'RN'),
        'Pérez S., Lily': ('Amplitud / Chile Vamos', 'Amplitud'),
        'Pérez V., Víctor': ('Unión Demócrata Independiente (UDI)', 'UDI'),
        'Quintana L., Jaime': ('Partido Por la Democracia (PPD)', 'PPD'),
        'Quinteros L., Rabindranath': ('Partido Socialista (PS)', 'PS'),
        'Tuma Z., Eugenio': ('Partido Por la Democracia (PPD)', 'PPD'),
        'Von Baer J., Ena': ('Unión Demócrata Independiente (UDI)', 'UDI'),
        'Walker P., Ignacio': ('Partido Demócrata Cristiano (PDC)', 'PDC'),
        'Walker P., Patricio': ('Partido Demócrata Cristiano (PDC)', 'PDC'),
        'Zaldívar L., Andrés': ('Partido Demócrata Cristiano (PDC)', 'PDC')
    }

    root = ET.fromstring(r.content)
    records = []
    vote_idx = 0

    for vot in root.iter('votacion'):
        det = vot.find('DETALLE_VOTACION')
        if det is not None and len(det) > 15:
            vote_idx += 1
            for v_item in det.findall('VOTO'):
                parl = v_item.findtext('PARLAMENTARIO', '').strip()
                sel = v_item.findtext('SELECCION', '').strip()
                is_yea = 1 if sel.lower() == 'si' else 0

                party_info = chile_party_map.get(parl, ('Independiente', 'Ind'))
                records.append({
                    'roll_call': str(vote_idx),
                    'person_id': parl,
                    'name': parl,
                    'party': party_info[0],
                    'party_code': party_info[1],
                    'is_yea': is_yea
                })

    df_cl = pd.DataFrame(records)
    df_cl.to_csv(out_file, index=False)
    print(f"[Chile] Saved {len(df_cl):,} votes across {df_cl['roll_call'].nunique()} senatorial roll calls.")
    return out_file


def fetch_all_countries(force=False):
    print("=" * 70)
    print(" FETCHING & CACHING VOTING DATASETS FOR ALL 11 COUNTRIES")
    print("=" * 70)
    fetch_us_multiyear(force=force)
    fetch_canada_cached()
    fetch_uk_cached()
    fetch_france(force=force)
    fetch_germany(force=force)
    fetch_sweden(force=force)
    fetch_denmark(force=force)
    fetch_finland(force=force)
    fetch_brazil(force=force)
    fetch_argentina(force=force)
    fetch_chile(force=force)
    print("\nAll 11 country datasets successfully cached locally in data/!")


if __name__ == "__main__":
    fetch_all_countries()
