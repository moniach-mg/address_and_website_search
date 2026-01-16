import aiohttp
import asyncio
import pandas as pd
from find_email import find_emails_on_website
from find_website import find_websites_for_df, get_domain_name
import os

async def main():
    # 1. Load the data
    input_file = "input_data/test_task.tsv"
    df = pd.read_csv(input_file, sep='\t')
    
    # Initialize 'Website' and 'Email' as object type immediately to avoid FutureWarnings
    df['Website'] = df.get('Website', None)
    df['Email'] = df.get('Email', None)
    df[['Website', 'Email']] = df[['Website', 'Email']].astype(object)

    # 2. Find websites for all companies in the file
    print(f"Starting website search for {len(df)} companies...")
    processed_df = await find_websites_for_df(df)

    # Ensure the Email column exists and is cast to object to avoid dtype warnings
    if 'Email' not in processed_df.columns:
        processed_df['Email'] = None
    processed_df['Email'] = processed_df['Email'].astype(object)

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
    }

    async with aiohttp.ClientSession(headers=headers) as session:
        for index, row in processed_df.iterrows():
            website = row['Website']
            company = row['Company Name']
            
            if not website or pd.isna(website):
                continue

            print(f"\n--- Searching emails for {company} ---")
            # Call the encapsulated function (returns a single best email string or None)
            best_email = await find_emails_on_website(session, website, get_domain_name)
            
            if best_email:
                print(f"Found: {best_email}")
                processed_df.at[index, 'Email'] = best_email
            else:
                print("No emails found.")

    # 4. Final Summary and Save
    websites_found = processed_df['Website'].notna().sum()
    emails_found = processed_df['Email'].notna().sum()
    
    print("\n" + "="*30)
    print("PROCESS SUMMARY")
    print(f"Total Companies: {len(processed_df)}")
    print(f"Websites Found:  {websites_found}")
    print(f"Emails Found:    {emails_found}")
    print("="*30)

    output_dir = "output_data"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    output_path = os.path.join(output_dir, "processed_results.tsv")
    processed_df.to_csv(output_path, sep='\t', index=False)
    print(f"\nResults saved to {output_path}")

if __name__ == "__main__":
    asyncio.run(main())