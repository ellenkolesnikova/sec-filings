import requests
import psycopg
from dotenv import load_dotenv
import os


load_dotenv()

CIK_NUMS = [320193, 789019, 1045810, 1018724, 1652044]

CONN_PARAMS = {
    "dbname": os.getenv("DBNAME"),
    "user": os.getenv("USER"),
    "host": os.getenv("HOST"),
    "port": int(os.getenv("PORT", "5432"))
}

def fetch_company(cik):

    url = "https://data.sec.gov/api/xbrl/companyfacts/" +  f"CIK{str(cik).zfill(10)}.json"

    # SEC requires a descriptive User-Agent in the format: "AppName ContactEmail"
    headers = {
        "User-Agent": "MyResearchApp ellen.kolesnikova@gmail.com"
    }

    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()

    data = response.json()
    
    
    return data


def parse_company(cik, data):
    company_rows = []
    filings_rows = []
    financials_rows = []
    
    entity_name = data["entityName"]
    
    METRICS = {
        "Revenues": "revenue",
        "RevenueFromContractWithCustomerExcludingAssessedTax": "revenue",
        "NetIncomeLoss": "net_income",
        "SalesRevenueNet": "revenue"
    }

    company_rows.append((cik, entity_name))

    us_gaap = data.get("facts", {}).get("us-gaap", {})

    for tag, metric in METRICS.items():
        entries = us_gaap.get(tag, {}).get("units", {}).get("USD", [])
        for item in entries:
            if item.get("form") != "10-K" or "start" not in item:
                continue
            filings_rows.append((
                item["accn"], cik, item["form"], item["filed"]))
            financials_rows.append((
                item["accn"], metric, item["start"], item["end"], item["val"]))
    return company_rows, filings_rows, financials_rows


def load(conn, company_rows, filings_rows, financials_rows):
    with conn.cursor() as cur:
        cur.executemany(
            """INSERT INTO companies (cik, name) VALUES (%s, %s)
            ON CONFLICT (cik) DO NOTHING;""",
            company_rows)
        cur.executemany(
            """INSERT INTO filings (accession, cik, form, filed)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (accession) DO NOTHING;""",
            filings_rows)
        cur.executemany(
            """INSERT INTO financials (accession, metric, period_start, period_end, value)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (accession, metric, period_start, period_end) DO NOTHING;""",
            financials_rows)



def main():
    failed = []
    with psycopg.connect(**CONN_PARAMS) as conn:
        for cik in CIK_NUMS:
            try:
                data = fetch_company(cik)
            except requests.RequestException:
                failed.append(cik)
                continue
            rows = parse_company(cik, data)
            with conn.transaction():   # commits each company separately
                load(conn, *rows)
    if failed:
        raise SystemExit(f"Failed CIKs: {failed}")

if __name__ == "__main__":
    main()