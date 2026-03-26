"""
Standards spider for crawling public contract repositories.

Crawls publicly accessible contract sources (UF, DOT, FHWA, state agencies)
and downloads contract PDFs/HTML for standards extraction.
"""

from __future__ import annotations
from pathlib import Path
from typing import List, Dict, Set
import json
import re
from urllib.parse import urljoin, urlparse
import time

# For web scraping (lightweight, no heavy dependencies)
try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("Warning: requests and beautifulsoup4 not installed. Install with: pip install requests beautifulsoup4")
    requests = None
    BeautifulSoup = None

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_STANDARDS_DIR = BASE_DIR / "data" / "standards" / "raw"
RAW_STANDARDS_DIR.mkdir(parents=True, exist_ok=True)

# Log file for tracking crawled URLs
CRAWL_LOG = BASE_DIR / "data" / "standards" / "crawl_log.json"


def load_crawl_log() -> Dict[str, Set[str]]:
    """Load the crawl log to track already crawled URLs."""
    if CRAWL_LOG.exists():
        with CRAWL_LOG.open("r", encoding="utf-8") as f:
            data = json.load(f)
            return {k: set(v) for k, v in data.items()}
    return {}


def save_crawl_log(log: Dict[str, Set[str]]) -> None:
    """Save the crawl log."""
    CRAWL_LOG.parent.mkdir(parents=True, exist_ok=True)
    with CRAWL_LOG.open("w", encoding="utf-8") as f:
        json.dump({k: list(v) for k, v in log.items()}, f, indent=2)


def is_pdf_url(url: str) -> bool:
    """Check if URL points to a PDF file."""
    parsed = urlparse(url)
    path = parsed.path.lower()
    return path.endswith(".pdf") or "pdf" in path.lower()


def download_file(url: str, output_path: Path, timeout: int = 30) -> bool:
    """
    Download a file from URL to output_path.
    
    Returns True if successful, False otherwise.
    """
    if requests is None:
        print("Error: requests library not available")
        return False
    
    try:
        response = requests.get(url, timeout=timeout, stream=True)
        response.raise_for_status()
        
        # Check content type
        content_type = response.headers.get("content-type", "").lower()
        if "pdf" not in content_type and not is_pdf_url(url):
            print(f"Warning: {url} doesn't appear to be a PDF (content-type: {content_type})")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        return True
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return False


def extract_pdf_links(html: str, base_url: str) -> List[str]:
    """Extract PDF links from HTML content."""
    if BeautifulSoup is None:
        return []
    
    soup = BeautifulSoup(html, "html.parser")
    links = []
    
    for a_tag in soup.find_all("a", href=True):
        href = a_tag.get("href", "")
        full_url = urljoin(base_url, href)
        
        if is_pdf_url(full_url):
            links.append(full_url)
    
    return links


def crawl_page(url: str, source_name: str, max_depth: int = 2, visited: Set[str] = None) -> List[str]:
    """
    Crawl a page and extract PDF links.
    
    Args:
        url: Starting URL
        source_name: Name of the source (e.g., "UF", "DOT")
        max_depth: Maximum depth to crawl
        visited: Set of already visited URLs
        
    Returns:
        List of PDF URLs found
    """
    if visited is None:
        visited = set()
    
    if url in visited or max_depth <= 0:
        return []
    
    visited.add(url)
    
    if requests is None:
        return []
    
    pdf_urls = []
    
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        
        content_type = response.headers.get("content-type", "").lower()
        
        if "html" in content_type:
            html = response.text
            found_pdfs = extract_pdf_links(html, url)
            pdf_urls.extend(found_pdfs)
            
            # Recursively crawl linked pages (limited depth)
            if max_depth > 1:
                soup = BeautifulSoup(html, "html.parser")
                for a_tag in soup.find_all("a", href=True):
                    href = a_tag.get("href", "")
                    next_url = urljoin(url, href)
                    if next_url not in visited and urlparse(next_url).netloc == urlparse(url).netloc:
                        pdf_urls.extend(crawl_page(next_url, source_name, max_depth - 1, visited))
        
        elif "pdf" in content_type or is_pdf_url(url):
            pdf_urls.append(url)
    
    except Exception as e:
        print(f"Error crawling {url}: {e}")
    
    return pdf_urls


def spider_crawl(seed_urls: List[Dict[str, str]], delay: float = 1.0) -> None:
    """
    Main spider function to crawl public contract repositories.
    
    Args:
        seed_urls: List of dicts with 'url' and 'source' keys
        delay: Delay between requests (seconds)
    
    Example seed_urls:
        [
            {"url": "https://procurement.ufl.edu/contracts/", "source": "UF"},
            {"url": "https://www.fhwa.dot.gov/programadmin/contracts/", "source": "FHWA"}
        ]
    """
    if requests is None:
        print("Error: requests library not installed. Install with: pip install requests beautifulsoup4")
        return
    
    log = load_crawl_log()
    all_pdf_urls: List[tuple[str, str]] = []  # (url, source)
    
    for seed in seed_urls:
        url = seed["url"]
        source = seed["source"]
        
        print(f"Crawling {source}: {url}")
        
        # Check if already crawled
        if source not in log:
            log[source] = set()
        
        if url in log[source]:
            print(f"  Already crawled: {url}")
            continue
        
        # Crawl the page
        pdf_urls = crawl_page(url, source, max_depth=2)
        
        for pdf_url in pdf_urls:
            if pdf_url not in log[source]:
                all_pdf_urls.append((pdf_url, source))
                log[source].add(pdf_url)
        
        time.sleep(delay)
    
    # Download PDFs
    print(f"\nDownloading {len(all_pdf_urls)} PDFs...")
    for pdf_url, source in all_pdf_urls:
        # Create filename from URL
        parsed = urlparse(pdf_url)
        filename = Path(parsed.path).name or "document.pdf"
        # Sanitize filename
        filename = re.sub(r'[^\w\-_\.]', '_', filename)
        
        output_dir = RAW_STANDARDS_DIR / source
        output_path = output_dir / filename
        
        if output_path.exists():
            print(f"  Skipping (exists): {filename}")
            continue
        
        print(f"  Downloading: {filename}")
        if download_file(pdf_url, output_path):
            print(f"    ✓ Saved to {output_path}")
        else:
            print(f"    ✗ Failed to download")
        
        time.sleep(delay)
    
    # Save crawl log
    save_crawl_log(log)
    print(f"\nCrawl complete. Log saved to {CRAWL_LOG}")


def main() -> None:
    """Example usage - configure your seed URLs here."""
    # Example seed URLs (replace with actual public contract repository URLs)
    seed_urls = [
        # Add your public contract repository URLs here
        # {"url": "https://procurement.ufl.edu/contracts/", "source": "UF"},
        # {"url": "https://www.fhwa.dot.gov/programadmin/contracts/", "source": "FHWA"},
    ]
    
    if not seed_urls:
        print("No seed URLs configured. Please edit src/standards_spider.py and add seed URLs.")
        print("\nExample:")
        print('  seed_urls = [')
        print('      {"url": "https://procurement.ufl.edu/contracts/", "source": "UF"},')
        print('  ]')
        return
    
    spider_crawl(seed_urls, delay=2.0)


if __name__ == "__main__":
    main()






