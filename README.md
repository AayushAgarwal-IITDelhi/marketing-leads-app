# Marketing Leads App

## Setup

Run once to create the virtual environment and install dependencies:

```
python3 setup.py
```

## Configure

Open `config.yaml` and fill in your API keys:

- `groq_api_key` — your Groq API key
- `contactout_api_key` — your ContactOut API key

Adjust `industries`, `target_seniority`, and run limits as needed.

## Run

Double-click `START.command` to execute the pipeline and generate `output/contacts.xlsx`.
