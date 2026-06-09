import json
import os
import time
from pathlib import Path

import openpyxl
import requests
import yaml


SEARCH_URL = "https://api.contactout.com/v1/people/search"
MAX_PAGES = 3
PAGE_SLEEP = 1.5
COMPANY_SLEEP = 1.5
RATE_LIMIT_SLEEP = 60


def load_config(path="config.yaml"):
    with open(path) as f:
        return yaml.safe_load(f)


def load_json(path):
    with open(path) as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def already_scraped_names(contacts_path):
    if not os.path.exists(contacts_path):
        return set()
    data = load_json(contacts_path)
    return {c["company_name"] for c in data}


def search_page(api_key, company_name, seniority, page):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "token": api_key,
    }
    body = {
        "company": [company_name],
        "seniority": seniority,
        "data_types": ["work_email", "phone"],
        "reveal_info": True,
        "page": page,
    }
    response = requests.post(SEARCH_URL, headers=headers, json=body)
    return response


def parse_profiles(profiles_dict, company_name, industry):
    contacts = []
    for linkedin_url, profile in profiles_dict.items():
        emails = profile.get("contact_info", {}).get("emails", [])
        phones = profile.get("contact_info", {}).get("phones", [])
        contacts.append({
            "company_name": company_name,
            "industry": industry,
            "name": profile.get("full_name", ""),
            "role": profile.get("title", ""),
            "email": emails[0] if emails else "",
            "phone": phones[0] if phones else "",
            "linkedin": linkedin_url,
        })
    return contacts


def fetch_contacts(api_key, company_name, industry, seniority, max_contacts):
    all_contacts = []

    for page in range(1, MAX_PAGES + 1):
        if page > 1:
            time.sleep(PAGE_SLEEP)

        resp = search_page(api_key, company_name, seniority, page)

        if resp.status_code == 402:
            return all_contacts, "credits_exhausted"

        if resp.status_code == 429:
            print(f"  ⚠ Rate limited. Sleeping {RATE_LIMIT_SLEEP}s and retrying...")
            time.sleep(RATE_LIMIT_SLEEP)
            resp = search_page(api_key, company_name, seniority, page)
            if resp.status_code == 429:
                print(f"  ⚠ Still rate limited after retry. Skipping page {page}.")
                break
            if resp.status_code == 402:
                return all_contacts, "credits_exhausted"

        if resp.status_code != 200:
            print(f"  ⚠ Non-200 response ({resp.status_code}) for '{company_name}' page {page}. Skipping.")
            break

        data = resp.json()
        profiles = data.get("profiles", {})
        if not profiles:
            break

        all_contacts.extend(parse_profiles(profiles, company_name, industry))

        metadata = data.get("metadata", {})
        total = metadata.get("total_results", 0)
        page_size = metadata.get("page_size", 25)
        if len(all_contacts) >= total or page * page_size >= total:
            break

    if max_contacts is not None:
        all_contacts = all_contacts[:max_contacts]

    return all_contacts, "ok"


def checkpoint(contacts_path, new_contacts):
    if os.path.exists(contacts_path):
        existing = load_json(contacts_path)
    else:
        existing = []
    existing.extend(new_contacts)
    save_json(contacts_path, existing)


def write_excel(contacts, output_path):
    output_path = Path(output_path).expanduser()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    seen_emails = set()
    deduped = []
    for c in contacts:
        email_key = c["email"].lower() if c["email"] else None
        if email_key and email_key in seen_emails:
            continue
        if email_key:
            seen_emails.add(email_key)
        deduped.append(c)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Contacts"

    headers = ["Company", "Industry", "Name", "Role", "Email", "Phone", "LinkedIn"]
    ws.append(headers)

    for c in deduped:
        ws.append([
            c["company_name"],
            c["industry"],
            c["name"],
            c["role"],
            c["email"],
            c["phone"],
            c["linkedin"],
        ])

    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 60)

    wb.save(output_path)
    print(f"✓ {len(deduped)} contacts → {output_path}")


def main():
    cfg = load_config()
    companies = load_json("data/companies.json")
    contacts_path = "data/contacts.json"

    api_key = cfg["contactout_api_key"]
    seniority = cfg["target_seniority"]
    max_contacts = cfg.get("max_contacts_per_company")
    output_path = cfg["output_path"]

    scraped = already_scraped_names(contacts_path)
    total = len(companies)

    for i, company in enumerate(companies):
        company_name = company["company_name"]
        industry = company["industry"]

        if company_name in scraped:
            print(f"⏭  Skipping {company_name} (already scraped)")
            continue

        contacts, status = fetch_contacts(
            api_key, company_name, industry, seniority, max_contacts
        )

        if status == "credits_exhausted":
            print(f"✗ Credits exhausted. Processed {i}/{total} companies.")
            print(f"  Partial results written to {contacts_path}")
            if contacts:
                checkpoint(contacts_path, contacts)
            break

        checkpoint(contacts_path, contacts)
        print(f"✓ {company_name}: {len(contacts)} contacts found")

        if i < total - 1:
            time.sleep(COMPANY_SLEEP)

    all_contacts = load_json(contacts_path) if os.path.exists(contacts_path) else []
    write_excel(all_contacts, output_path)


if __name__ == "__main__":
    main()
