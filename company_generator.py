import json
import yaml
from groq import Groq


def load_config(path="config.yaml"):
    with open(path) as f:
        return yaml.safe_load(f)


def build_prompt(industry, n, fest_name, fest_description):
    return (
        f"You are a sponsorship consultant for {fest_name}.\n"
        f"Fest description: {fest_description}\n\n"
        f"List the top {n} Indian companies in the '{industry}' industry "
        f"ranked by their likelihood to sponsor a college fest targeting the "
        f"18-25 urban demographic.\n\n"
        f"Respond with valid JSON only, in exactly this format:\n"
        f'{{"companies": [\n'
        f'  {{"company_name": "...", "industry": "{industry}", "why_relevant": "..."}},\n'
        f"  ...\n"
        f"]}}"
    )


def fetch_companies_for_industry(client, industry, n, fest_name, fest_description):
    prompt = build_prompt(industry, n, fest_name, fest_description)
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": prompt}],
    )
    raw = response.choices[0].message.content
    data = json.loads(raw)
    return data["companies"]


def main():
    cfg = load_config()

    industries = cfg["industries"]
    if cfg.get("max_industries") is not None:
        industries = industries[: cfg["max_industries"]]

    n = cfg.get("max_companies_per_industry") or 20
    fest_name = cfg["fest_name"]
    fest_description = cfg["fest_description"]

    client = Groq(api_key=cfg["groq_api_key"])

    all_companies = []

    for industry in industries:
        try:
            companies = fetch_companies_for_industry(
                client, industry, n, fest_name, fest_description
            )
            all_companies.extend(companies)
            print(f"✓ {industry}: {len(companies)} companies")
        except Exception as e:
            print(f"⚠ Warning: failed to fetch companies for '{industry}': {e}")

    with open("data/companies.json", "w") as f:
        json.dump(all_companies, f, indent=2, ensure_ascii=False)

    print(f"✓ Total: {len(all_companies)} companies → data/companies.json")


if __name__ == "__main__":
    main()
