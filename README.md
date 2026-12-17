# LLM Web Crawler

An asynchronous crawler that reads listing pages and uses a language model to turn each item into a structured record. The current setup collects furniture products: name, brand, designer, dimensions, images and description.

## How it works

```mermaid
flowchart LR
    p["Listing page"] --> c["Crawl4AI loads it"]
    c --> l["LLM extracts fields"]
    l --> v["Pydantic schema"]
    v --> s["Skip incomplete and repeated items"]
    s --> o["CSV"]
```

It moves through the pages until nothing new is found, and waits two seconds between requests.

## Run it

```bash
pip install -r requirements.txt
echo "GROQ_API_KEY=your_key" > .env
python main.py
```

## Crawl another site

Change three values in `config.py`: the page address, the CSS selector for one item, and the fields an item must have. The record itself is defined in `models/venue.py`.

Check a site's terms and robots.txt before crawling it.
