import asyncio
import sys
import traceback
from crawl4ai import AsyncWebCrawler
from dotenv import load_dotenv

from config import BASE_URL, CSS_SELECTOR, REQUIRED_KEYS
from utils.data_utils import save_venues_to_csv
from utils.scraper_utils import (
    fetch_and_process_page,
    get_browser_config,
    get_llm_strategy,
)

load_dotenv()

async def crawl_venues(css_selector=None):
    """
    Main function to crawl venue data from the website.
    
    Args:
        css_selector (str, optional): CSS selector for venue elements,
                                     or None to auto-determine.
    """
    print("Starting venue crawl...")
    print(f"Using BASE_URL: {BASE_URL}")
    
    # Initialize configurations
    browser_config = get_browser_config()
    llm_strategy = get_llm_strategy()
    session_id = "venue_crawl_session"
    
    # Use provided selector, config value, or auto-determine
    selector_to_use = css_selector or CSS_SELECTOR or "auto"
    print(f"Using CSS selector: {selector_to_use}")
    
    # Initialize state variables
    page_number = 1
    all_venues = []
    seen_names = set()
    
    try:
        # Start the web crawler context
        # https://docs.crawl4ai.com/api/async-webcrawler/#asyncwebcrawler
        print("Initializing web crawler...")
        async with AsyncWebCrawler(config=browser_config) as crawler:
            print("Web crawler initialized successfully.")
            
            while True:
                print(f"Processing page {page_number}...")
                # Fetch and process data from the current page
                venues, no_results_found = await fetch_and_process_page(
                    crawler,
                    page_number,
                    BASE_URL,
                    selector_to_use,
                    llm_strategy,
                    session_id,
                    REQUIRED_KEYS,
                    seen_names,
                )
                
                if no_results_found:
                    print("No more venues found. Ending crawl.")
                    break  # Stop crawling when "No Results Found" message appears
                
                if not venues:
                    print(f"No venues extracted from page {page_number}.")
                    break  # Stop if no venues are extracted
                
                # Add the venues from this page to the total list
                all_venues.extend(venues)
                page_number += 1  # Move to the next page
                
                # Pause between requests to be polite and avoid rate limits
                await asyncio.sleep(2)  # Adjust sleep time as needed
        
        # Save the collected venues to a CSV file
        if all_venues:
            save_venues_to_csv(all_venues, "complete_venues.csv")
            print(f"Saved {len(all_venues)} venues to 'complete_venues.csv'.")
        else:
            print("No venues were found during the crawl.")
        
        # Display usage statistics for the LLM strategy
        llm_strategy.show_usage()
    
    except Exception as e:
        print(f"ERROR: An exception occurred during crawling: {str(e)}")
        traceback.print_exc()

def main():
    """
    Entry point of the script.
    """
    print("Starting main function...")
    
    # Check if a CSS selector was provided as a command line argument
    css_selector = None
    if len(sys.argv) > 1:
        css_selector = sys.argv[1]
        print(f"Using command line CSS selector: {css_selector}")
    
    # Run the async function
    try:
        asyncio.run(crawl_venues(css_selector))
    except Exception as e:
        print(f"ERROR: Failed to run async function: {str(e)}")
        traceback.print_exc()

if __name__ == "__main__":
    print("Script execution started")
    main()
    print("Script execution completed")