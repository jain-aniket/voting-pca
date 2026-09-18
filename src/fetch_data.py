"""
Data fetching module for US, Canadian, and UK voting records.
All data is downloaded from official and public open-access repositories.
No accounts or API keys required.
"""

import os
import sys
import time
import requests
import xml.etree.ElementTree as ET
import pandas as pd
import yaml

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


def fetch_us_data(force=False):
    """
    Downloads US House of Representatives voting records and member roster (116th Congress, 1st session, Sept 2019).
    Source: UC Berkeley Data 100 open courseware / ProPublica / unitedstates github.
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    votes_file = os.path.join(DATA_DIR, "votes.csv")
    legs_file = os.path.join(DATA_DIR, "legislators-2019.yaml")

    votes_url = "https://raw.githubusercontent.com/DS-100/su24-materials/main/lecture/lec24/data/votes.csv"
    legs_url = "https://raw.githubusercontent.com/DS-100/su24-materials/main/lecture/lec24/data/legislators-2019.yaml"

    if force or not os.path.exists(votes_file):
        print("Downloading US House roll call votes (votes.csv)...")
        r = requests.get(votes_url, timeout=30)
        r.raise_for_status()
        with open(votes_file, "wb") as f:
            f.write(r.content)
        print(f"  Saved {votes_file} ({len(r.content):,} bytes)")
    else:
        print(f"US votes.csv already exists at {votes_file}")

    if force or not os.path.exists(legs_file):
        print("Downloading US legislator roster (legislators-2019.yaml)...")
        r = requests.get(legs_url, timeout=30)
        r.raise_for_status()
        with open(legs_file, "wb") as f:
            f.write(r.content)
        print(f"  Saved {legs_file} ({len(r.content):,} bytes)")
    else:
        print(f"US legislators-2019.yaml already exists at {legs_file}")

    return votes_file, legs_file


def fetch_canada_data(start_vote=100, num_votes=60, force=False):
    """
    Fetches Canadian House of Commons roll call votes from ourcommons.ca official open data portal.
    Parliament 44, Session 1 (Spring 2022).
    Extracts each MP's vote, party affiliation, province, and constituency.
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    raw_file = os.path.join(DATA_DIR, "canada_votes_raw.csv")
    mps_file = os.path.join(DATA_DIR, "canada_mps.csv")

    if not force and os.path.exists(raw_file) and os.path.exists(mps_file):
        print(f"Canada data already exists at {raw_file}")
        return pd.read_csv(raw_file), pd.read_csv(mps_file)

    print(f"Fetching {num_votes} Canadian parliamentary roll call votes from ourcommons.ca (Votes {start_vote} to {start_vote + num_votes - 1})...")
    headers = {"User-Agent": "VotingPCAAnalysis/1.0 (academic research)"}
    records = []
    mps = {}

    for i, v in enumerate(range(start_vote, start_vote + num_votes)):
        url = f"https://www.ourcommons.ca/Members/en/Votes/44/1/{v}/xml"
        try:
            r = requests.get(url, headers=headers, timeout=15)
            if r.status_code != 200:
                print(f"  Warning: Vote {v} returned HTTP {r.status_code}, skipping.")
                continue
            root = ET.fromstring(r.content)
            for p in root:
                pid = p.findtext("PersonId")
                fname = p.findtext("PersonOfficialFirstName") or ""
                lname = p.findtext("PersonOfficialLastName") or ""
                full_name = f"{fname} {lname}".strip()
                party = p.findtext("CaucusShortName") or "Unknown"
                province = p.findtext("ConstituencyProvinceTerritoryName") or ""
                constituency = p.findtext("ConstituencyName") or ""
                is_yea = p.findtext("IsVoteYea") == "true"
                is_nay = p.findtext("IsVoteNay") == "true"
                is_paired = p.findtext("IsVotePaired") == "true"
                vote_val = p.findtext("VoteValueName") or ("Yea" if is_yea else ("Nay" if is_nay else "Other"))

                records.append({
                    "roll_call": str(v),
                    "person_id": pid,
                    "name": full_name,
                    "party": party,
                    "province": province,
                    "constituency": constituency,
                    "vote": vote_val,
                    "is_yea": 1 if is_yea else 0
                })

                if pid not in mps:
                    mps[pid] = {
                        "person_id": pid,
                        "name": full_name,
                        "first_name": fname,
                        "last_name": lname,
                        "party": party,
                        "province": province,
                        "constituency": constituency
                    }
            if (i + 1) % 10 == 0 or (i + 1) == num_votes:
                print(f"  Processed {i + 1}/{num_votes} votes ({len(records):,} records)...")
        except Exception as e:
            print(f"  Error fetching vote {v}: {e}")

    df_records = pd.DataFrame(records)
    df_mps = pd.DataFrame(list(mps.values()))

    df_records.to_csv(raw_file, index=False)
    df_mps.to_csv(mps_file, index=False)
    print(f"Successfully saved {len(df_records):,} Canadian vote records and {len(df_mps)} MPs.")
    return df_records, df_mps


def fetch_uk_data(num_divisions=50, force=False):
    """
    Fetches UK House of Commons divisions from the official Commons Votes API:
    https://commonsvotes-api.parliament.uk
    Extracts division votes, MP names, parties, and constituencies.
    """
    os.makedirs(DATA_DIR, exist_ok=True)
    raw_file = os.path.join(DATA_DIR, "uk_votes_raw.csv")
    mps_file = os.path.join(DATA_DIR, "uk_mps.csv")

    if not force and os.path.exists(raw_file) and os.path.exists(mps_file):
        print(f"UK data already exists at {raw_file}")
        return pd.read_csv(raw_file), pd.read_csv(mps_file)

    print(f"Fetching {num_divisions} UK House of Commons divisions from commonsvotes-api.parliament.uk...")
    headers = {"User-Agent": "VotingPCAAnalysis/1.0 (academic research)"}
    search_url = f"https://commonsvotes-api.parliament.uk/data/divisions.json/search?take={num_divisions}"
    
    r = requests.get(search_url, headers=headers, timeout=20)
    r.raise_for_status()
    divisions = r.json()

    records = []
    mps = {}

    for i, div in enumerate(divisions):
        div_id = div["DivisionId"]
        title = div.get("Title", f"Division {div_id}")
        det_url = f"https://commonsvotes-api.parliament.uk/data/division/{div_id}.json"
        try:
            r_det = requests.get(det_url, headers=headers, timeout=15)
            if r_det.status_code != 200:
                continue
            d_data = r_det.json()

            for aye in d_data.get("Ayes", []):
                mid = str(aye.get("MemberId"))
                name = aye.get("Name", "")
                party = aye.get("Party", "Unknown")
                records.append({
                    "roll_call": str(div_id),
                    "person_id": mid,
                    "name": name,
                    "party": party,
                    "vote": "Aye",
                    "is_yea": 1
                })
                if mid not in mps:
                    mps[mid] = {"person_id": mid, "name": name, "party": party}

            for noe in d_data.get("Noes", []):
                mid = str(noe.get("MemberId"))
                name = noe.get("Name", "")
                party = noe.get("Party", "Unknown")
                records.append({
                    "roll_call": str(div_id),
                    "person_id": mid,
                    "name": name,
                    "party": party,
                    "vote": "No",
                    "is_yea": 0
                })
                if mid not in mps:
                    mps[mid] = {"person_id": mid, "name": name, "party": party}

            if (i + 1) % 10 == 0 or (i + 1) == len(divisions):
                print(f"  Processed {i + 1}/{len(divisions)} UK divisions...")
        except Exception as e:
            print(f"  Error fetching division {div_id}: {e}")

    df_records = pd.DataFrame(records)
    df_mps = pd.DataFrame(list(mps.values()))

    df_records.to_csv(raw_file, index=False)
    df_mps.to_csv(mps_file, index=False)
    print(f"Successfully saved {len(df_records):,} UK vote records and {len(df_mps)} MPs.")
    return df_records, df_mps


if __name__ == "__main__":
    print("=== Fetching US Data ===")
    fetch_us_data()

    print("\n=== Fetching Canada Data ===")
    fetch_canada_data(start_vote=100, num_votes=60)

    print("\n=== Fetching UK Data ===")
    fetch_uk_data(num_divisions=50)

    print("\nData collection complete.")
