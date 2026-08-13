"""
Apollo.io Tech Recruiter Finder - United States
Exports results to Excel (.xlsx)

Setup:
  1. Create a free account at https://apollo.io
  2. Get your API key from https://app.apollo.io/#/settings/integrations
  3. Set it as environment variable: export APOLLO_API_KEY="your_key"
     Or paste it below replacing the placeholder.
"""

import requests
import json
import os
import sys
from datetime import datetime

API_KEY = os.environ.get("APOLLO_API_KEY", "YOUR_API_KEY_HERE")

if API_KEY == "YOUR_API_KEY_HERE":
    print("Set your Apollo API key first:")
    print('  export APOLLO_API_KEY="your_key"')
    print("Get one free at: https://app.apollo.io/#/settings/integrations")
    sys.exit(1)

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
except ImportError:
    print("Install openpyxl: pip install openpyxl")
    sys.exit(1)


def search_recruiters(page=1, per_page=25):
    url = "https://api.apollo.io/api/v1/mixed_people/search"

    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-cache",
    }

    payload = {
        "api_key": API_KEY,
        "person_titles": [
            "Technical Recruiter",
            "Tech Recruiter",
            "Senior Technical Recruiter",
            "Senior Recruiter",
            "Recruiter",
            "Lead Technical Recruiter",
            "Staffing Manager",
            "Talent Acquisition Specialist",
            "Recruiting Lead",
            "Head of Recruiting",
        ],
        "person_locations": ["United States"],
        "page": page,
        "per_page": per_page,
        "sort_by_field": "contact_last_activity_date",
        "sort_ascending": False,
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code != 200:
        print(f"API Error {response.status_code}: {response.text}")
        return None

    return response.json()


def export_to_excel(recruiters, filename=None):
    if not filename:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"Tech_Recruiters_US_{timestamp}.xlsx"

    wb = Workbook()
    ws = wb.active
    ws.title = "Tech Recruiters US"

    headers = [
        "Name",
        "Title",
        "Company",
        "Email",
        "LinkedIn URL",
        "Location",
        "Phone",
        "Company Size",
        "Industry",
    ]

    header_fill = PatternFill(
        start_color="1F4E79", end_color="1F4E79", fill_type="solid"
    )
    header_font = Font(color="FFFFFF", bold=True, size=12)

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    for row_idx, person in enumerate(recruiters, 2):
        ws.cell(row=row_idx, column=1, value=person.get("name", ""))
        ws.cell(row=row_idx, column=2, value=person.get("title", ""))

        organization = person.get("organization", {})
        ws.cell(row=row_idx, column=3, value=organization.get("name", ""))
        ws.cell(row=row_idx, column=4, value=person.get("email", ""))
        ws.cell(row=row_idx, column=5, value=person.get("linkedin_url", ""))
        ws.cell(row=row_idx, column=6, value=person.get("city", ""))
        ws.cell(row=row_idx, column=7, value=person.get("phone", ""))

        org_size = organization.get("estimated_num_employees", "")
        ws.cell(row=row_idx, column=8, value=org_size)
        ws.cell(row=row_idx, column=9, value=organization.get("industry", ""))

    for col in ws.columns:
        max_length = 0
        for cell in col:
            if cell.value:
                max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[cell.column_letter].width = min(max_length + 4, 40)

    output_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", filename
    )
    wb.save(output_path)
    print(f"\nExcel saved: {output_path}")
    return output_path


def main():
    print("Searching Apollo.io for Tech Recruiters in United States...\n")

    all_recruiters = []
    max_pages = 3

    for page in range(1, max_pages + 1):
        print(f"Fetching page {page}...")
        data = search_recruiters(page=page, per_page=25)

        if not data:
            print(f"Failed on page {page}. Stopping.")
            break

        people = data.get("people", [])
        if not people:
            print("No more results.")
            break

        all_recruiters.extend(people)
        total = data.get("total", "unknown")
        print(f"  Found {len(people)} recruiters (total available: {total})")

    if not all_recruiters:
        print("No recruiters found.")
        sys.exit(1)

    print(f"\nTotal recruiters collected: {len(all_recruiters)}")

    filepath = export_to_excel(all_recruiters)

    print(f"\n--- Sample Results ---")
    for r in all_recruiters[:5]:
        org = r.get("organization", {}).get("name", "Unknown")
        print(f"  {r.get('name', 'N/A')} | {r.get('title', 'N/A')} | {org}")


if __name__ == "__main__":
    main()
