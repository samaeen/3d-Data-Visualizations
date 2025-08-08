import requests
from bs4 import BeautifulSoup
import pandas as pd
from urllib.parse import urljoin
import os

base_url="https://www.worldometers.info/population/"


# HEADERS to mimic a browser
headers = {
    "User-Agent": "Mozilla/5.0"
}

# Get main page content
response = requests.get(base_url, headers=headers)
soup = BeautifulSoup(response.content, "lxml")

# STEP 1: Find the <h2> tag with specific text
h2_tag = soup.find("h2", string="Population of Countries")
if not h2_tag:
    raise Exception("Couldn't find the <h2>Population of Countries</h2>")

# STEP 2: Get the following <ul> inside the correct <div>
target_div = h2_tag.find_parent("div")
ul_tag = h2_tag.find_next_sibling("ul")

if not ul_tag:
    raise Exception("Couldn't find <ul> after <h2>")

# Create folder to save CSVs
os.makedirs("csv_output", exist_ok=True)

# STEP 3: Iterate over each <li><a> link
for li in ul_tag.find_all("li"):
    a_tag = li.find("a", href=True)
    if not a_tag:
        continue

    relative_link = a_tag["href"]
    full_link = urljoin(base_url, relative_link)
    print(f"Processing: {full_link}")

    # Get the linked page
    country_page = requests.get(full_link, headers=headers)
    country_soup = BeautifulSoup(country_page.content, "lxml")

    # STEP 4: Find the <table> with correct class
    table = country_soup.find("table", class_="datatable")
    if not table:
        print(f"No table found for {full_link}")
        continue

    # STEP 5: Use pandas to parse the table
    try:
        df = pd.read_html(str(table))[0]

        # Generate filename from link or anchor text
        country_name = a_tag.text.strip().replace(" ", "_").replace("/", "_")
        filename = f"csv_output/{country_name}.csv"

        df.to_csv(filename, index=False)
        print(f"Saved: {filename}")
    except Exception as e:
        print(f"Error parsing table: {e}")