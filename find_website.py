
import asyncio
import aiohttp
import pandas as pd
from urllib.parse import urlparse
from dotenv import load_dotenv
import os

load_dotenv()
BRAVE_API_KEY = os.getenv("BRAVE_API_KEY")

BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"

def get_domain_name(url):
    """Extracts the core domain name label, handling multi-part TLDs."""
    try:
        netloc = urlparse(url).netloc.lower()
        if netloc.startswith("www."):
            netloc = netloc[4:]
        parts = netloc.split('.')
        if len(parts) >= 2:
            # Returns the first significant part of the netloc for matching
            return parts[0]
        return netloc
    except:
        return ""

def get_acronym(text):
    """Generates an acronym from the text (e.g., 'Advanced Menstrual Care' -> 'amc')."""
    words = str(text).split()
    if len(words) > 1:
        return "".join(word[0] for word in words if word).lower()
    return ""


async def brave_search_async(session, company_name):
    query = f"{company_name} official website"
    params = {"q": query}
    headers = {
        "Accept": "application/json",
        "X-Subscription-Token": BRAVE_API_KEY,
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    }
    excluded_domains = [
        'linkedin', 'instagram', 'facebook', 'twitter', 
        'zoominfo', 'apollo', 'yelp', 'wikipedia', 'youtube', 
        'pinterest', 'crunchbase'
    ]

    try:
        async with session.get(BRAVE_SEARCH_URL, params=params, headers=headers, timeout=60, allow_redirects=True) as response:
            if response.status != 200:
                return None

            results = await response.json()
            web_results = results.get("web", {}).get("results", [])

            clean_company_name = "".join(filter(str.isalnum, str(company_name))).lower()
            acronym = get_acronym(company_name)

            for res in web_results:
                res_url = res.get('url', '')
                domain = get_domain_name(res_url).lower()

                if domain and domain not in excluded_domains:
                    is_match = (clean_company_name in domain or domain in clean_company_name)
                    is_acronym_match = (acronym and acronym in domain)
                
                    if is_match or is_acronym_match:
                        parsed_url = urlparse(res_url)
                        return f"{parsed_url.scheme}://{parsed_url.netloc}/"
            
    except Exception as e:
        print(f"Error searching for {company_name}: {e}")
    return None

async def find_websites_for_df(df):
    """Processes the dataframe and populates the 'Website' column."""
    if 'Company Name' not in df.columns:
        print("Column 'Company Name' not found.")
        return df

    # Ensure the Website column exists and is typed for strings to avoid FutureWarnings
    if 'Website' not in df.columns:
        df['Website'] = None
    df['Website'] = df['Website'].astype(object)

    async with aiohttp.ClientSession() as session:
        for index, row in df.iterrows():
            company = row['Company Name']
            if pd.isna(company):
                continue
                
            print(f"Searching for: {company}")
            website = await brave_search_async(session, company)
            df.at[index, 'Website'] = website
            
            if website:
                print(f"Found: {website}")
            else:
                print("No website found.")
                
            await asyncio.sleep(1) # Rate limiting
    return df

async def main():
    # Example usage for testing standalone
    input_df = pd.read_csv("input_data/test_task.tsv", sep='\t')
    # Test with a small sample
    test_df = input_df.dropna(subset=['Company Name']).sample(n=5).copy()
    result_df = await find_websites_for_df(test_df)
    print("\nResulting DataFrame sample:")
    print(result_df[['Company Name', 'Website']])

if __name__ == "__main__":
    asyncio.run(main())