import re
import validators
from typing import List
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import aiohttp


def find_emails(text: str) -> List[str]:
    """
    Extract and validate email addresses from the given text.
    """
    # This pattern captures the potential email part.
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    
    potential_emails = re.findall(email_pattern, str(text))
    
    # Extensions to exclude
    excluded_extensions = ('.svg', '.jpg', '.jpeg', '.png', '.gif', '.webp')
    
    # Validation, deduplication, and file extension filtering
    emails_validated = list(set(
        email for email in potential_emails 
        if validators.email(email) 
        and not email.lower().endswith(excluded_extensions)
        and "example.com" not in email.lower() # Exclude example emails
    ))

    return emails_validated

async def find_emails_on_website(session: aiohttp.ClientSession, website: str, get_domain_name_func) -> str:
    """
    Crawls all unique internal subpages of a website to find the most relevant email.
    Returns a single string (the email) or None.
    """
    emails = set()
    visited_urls = set()
    to_visit = [website]
    
    # Excluded extensions for pages
    excluded_ext = ('.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp', '.pdf', '.zip', '.css', '.js')
    base_domain = get_domain_name_func(website)

    try:
        # Limit total pages crawled to avoid getting blocked or infinite loops
        max_pages = 15
        pages_count = 0

        while to_visit and pages_count < max_pages:
            current_url = to_visit.pop(0)
            if current_url in visited_urls:
                continue
            
            visited_urls.add(current_url)
            pages_count += 1

            try:
                async with session.get(current_url, timeout=10, allow_redirects=True) as response:
                    if not response.ok:
                        continue

                    raw_html = await response.text(errors='ignore')
                    # Extract emails from current page
                    emails.update(find_emails(raw_html))

                    # Parse links to find ALL subpages
                    soup = BeautifulSoup(raw_html, 'lxml')
                    for a in soup.find_all("a", href=True):
                        href = a['href']
                        if href.startswith(('tel:', 'javascript:', 'mailto:')):
                            continue
                        
                        full_url = urljoin(website, href).split('#')[0].rstrip('/')
                        
                        if full_url not in visited_urls and full_url not in to_visit:
                            # Verify it's an internal link
                            link_domain = get_domain_name_func(full_url)
                            
                            # Crawl all internal pages (removed the 'is_likely_contact' filter)
                            if (base_domain in link_domain or full_url.startswith(website)) and not full_url.lower().endswith(excluded_ext):
                                to_visit.append(full_url)

            except Exception:
                continue

    except Exception as e:
        print(f"Error crawling {website}: {e}")
    
    if not emails:
        return None

    # If only one email is found, return it immediately
    if len(emails) == 1:
        return list(emails)[0]

    # Logic to choose the most likely relevant email (only runs if multiple are found)
    priority_keywords = ['contact', 'info', 'support', 'office', 'hello', 'admin']
    
    def email_priority_score(email):
        email_lower = email.lower()
        for i, word in enumerate(priority_keywords):
            if word in email_lower:
                return i
        return len(priority_keywords)

    sorted_emails = sorted(list(emails), key=email_priority_score)
    return sorted_emails[0]
