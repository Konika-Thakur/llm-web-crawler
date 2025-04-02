import json
import os
from typing import List, Set, Tuple

from crawl4ai import (
    AsyncWebCrawler,
    BrowserConfig,
    CacheMode,
    CrawlerRunConfig,
    LLMExtractionStrategy,
)

from models.venue import Venue
from utils.data_utils import is_complete_venue, is_duplicate_venue


def get_browser_config() -> BrowserConfig:
    """
    Returns the browser configuration for the crawler.

    Returns:
        BrowserConfig: The configuration settings for the browser.
    """
    # https://docs.crawl4ai.com/core/browser-crawler-config/
    return BrowserConfig(
        browser_type="chromium",  # Type of browser to simulate
        headless=False,  # Whether to run in headless mode (no GUI)
        verbose=True,  # Enable verbose logging
    )


def get_llm_strategy() -> LLMExtractionStrategy:
    """
    Returns the configuration for the language model extraction strategy.

    Returns:
        LLMExtractionStrategy: The settings for how to extract data using LLM.
    """
def get_llm_strategy() -> LLMExtractionStrategy:
    """
    Returns the configuration for the language model extraction strategy.

    Returns:
        LLMExtractionStrategy: The settings for how to extract data using LLM.
    """
    return LLMExtractionStrategy(
        provider="groq/deepseek-r1-distill-llama-70b",
        api_token=os.getenv("GROQ_API_KEY"),
        schema=Venue.model_json_schema(),  # You'll need to update this model
        extraction_type="schema",
        instruction=(
            "Extract all furniture product objects with 'product_name','image_urls', 'brand_name',"
            "'designer_name', 'dimensions','furniture_type', and a 2 sentence description of the "
            "product from the following content, extract data for 'Arne','Almora' ,'Andy 13','Elissa','First','Lilas','Livre','Sophie','Stami'."
        ),
        input_format="markdown",
        verbose=True,
    )

async def check_no_results(
    crawler: AsyncWebCrawler,
    url: str,
    session_id: str,
) -> bool:
    """
    Checks if the "No Results Found" message is present on the page.

    Args:
        crawler (AsyncWebCrawler): The web crawler instance.
        url (str): The URL to check.
        session_id (str): The session identifier.

    Returns:
        bool: True if "No Results Found" message is found, False otherwise.
    """
    # Fetch the page without any CSS selector or extraction strategy
    result = await crawler.arun(
        url=url,
        config=CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            session_id=session_id,
        ),
    )

    if result.success:
        if "No Results Found" in result.cleaned_html:
            return True
    else:
        print(
            f"Error fetching page for 'No Results Found' check: {result.error_message}"
        )

    return False



async def fetch_and_process_page(
    crawler: AsyncWebCrawler,
    page_number: int,
    base_url: str,
    css_selector: str,  # This can now be None
    llm_strategy: LLMExtractionStrategy,
    session_id: str,
    required_keys: List[str],
    seen_names: Set[str],
) -> Tuple[List[dict], bool]:
    """
    Fetches and processes a single page of venue data.
    
    Args:
        crawler (AsyncWebCrawler): The web crawler instance.
        page_number (int): The page number to fetch.
        base_url (str): The base URL of the website.
        css_selector (str): The CSS selector to target the content, or None to auto-determine.
        llm_strategy (LLMExtractionStrategy): The LLM extraction strategy.
        session_id (str): The session identifier.
        required_keys (List[str]): List of required keys in the venue data.
        seen_names (Set[str]): Set of venue names that have already been seen.
        
    Returns:
        Tuple[List[dict], bool]:
            - List[dict]: A list of processed venues from the page.
            - bool: A flag indicating if the "No Results Found" message was encountered.
    """
    url = f"{base_url}?page={page_number}"
    print(f"Loading page {page_number}...")
    
    # Check if "No Results Found" message is present
    no_results = await check_no_results(crawler, url, session_id)
    if no_results:
        return [], True  # No more results, signal to stop crawling
    
    # Auto-determine CSS selector if not provided
    if css_selector is None or css_selector == "auto":
        css_selector = await determine_css_selector(crawler, url, session_id, required_keys)
    
    # Fetch page content with the extraction strategy
    result = await crawler.arun(
        url=url,
        config=CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,  # Do not use cached data
            extraction_strategy=llm_strategy,  # Strategy for data extraction
            css_selector=css_selector,  # Target specific content on the page
            session_id=session_id,  # Unique session ID for the crawl
        ),
    )
    
    # Rest of the function remains unchanged
    # ...

    if not (result.success and result.extracted_content):
        print(f"Error fetching page {page_number}: {result.error_message}")
        return [], False

    # Parse extracted content
    extracted_data = json.loads(result.extracted_content)
    if not extracted_data:
        print(f"No venues found on page {page_number}.")
        return [], False

    # After parsing extracted content
    print("Extracted data:", extracted_data)

    # Process venues
    complete_venues = []
    for venue in extracted_data:
        # Debugging: Print each venue to understand its structure
        print("Processing venue:", venue)

        # Ignore the 'error' key if it's False
        if venue.get("error") is False:
            venue.pop("error", None)  # Remove the 'error' key if it's False

        if not is_complete_venue(venue, required_keys):
            continue  # Skip incomplete venues

        if is_duplicate_venue(venue["product_name"], seen_names):
            print(f"Duplicate venue '{venue['product_name']}' found. Skipping.")
            continue  # Skip duplicate venues

        # Add venue to the list
        seen_names.add(venue["product_name"])
        complete_venues.append(venue)

    if not complete_venues:
        print(f"No complete venues found on page {page_number}.")
        return [], False

    print(f"Extracted {len(complete_venues)} venues from page {page_number}.")
    return complete_venues, False  # Continue crawling


async def determine_css_selector(
    crawler: AsyncWebCrawler,
    url: str,
    session_id: str,
    required_keys: List[str]
) -> str:
    """
    Automatically determines an appropriate CSS selector for venue elements.
    
    Args:
        crawler (AsyncWebCrawler): The web crawler instance.
        url (str): The URL to analyze.
        session_id (str): The session identifier.
        required_keys (List[str]): List of required keys to look for in content.
        
    Returns:
        str: The determined CSS selector or a default fallback.
    """
    # Common container selectors to try
    potential_selectors = [
        ".venue-card", ".venue-list .item", ".venue", 
        ".listing-card", ".result-item", ".search-result",
        "article", ".card", ".product-card", ".listing",
        "div[class*='venue']", "div[class*='card']", "div[class*='result']",
        "div[class*='listing']", "div[class*='item']"
    ]
    
    # Fetch the page to analyze
    result = await crawler.arun(
        url=url,
        config=CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            session_id=session_id,
        ),
    )
    
    if not result.success:
        print(f"Error analyzing page structure: {result.error_message}")
        return ".venue-card"  # Default fallback
    
    # Try to find which selector gives the most promising results
    best_selector = None
    best_score = 0
    
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(result.cleaned_html, 'html.parser')
    
    for selector in potential_selectors:
        try:
            elements = soup.select(selector)
            
            if not elements:
                continue
                
            # Score this selector based on element count and content relevance
            element_count = len(elements)
            if element_count < 2:  # We want multiple results
                continue
                
            # Check if elements likely contain venue info by looking for key terms
            relevance_score = 0
            for element in elements[:5]:  # Check first few elements
                text = element.get_text().lower()
                # Look for terms related to venues
                for key in required_keys + ["address", "venue", "event", "space", "contact"]:
                    if key.lower() in text:
                        relevance_score += 1
                        
            # Calculate final score (weighting both count and relevance)
            score = (min(element_count, 20) * 0.5) + (relevance_score * 0.5)
            
            if score > best_score:
                best_score = score
                best_selector = selector
                
        except Exception as e:
            print(f"Error with selector '{selector}': {e}")
    
    if best_selector and best_score > 2:  # Minimum threshold for confidence
        print(f"Auto-determined CSS selector: {best_selector} (score: {best_score})")
        return best_selector
    else:
        print("Could not determine reliable selector, using default")
        return ".venue-card"  # Default fallback