import aiohttp
import asyncio
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import pickle
import logging
import os

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)

# Constants
FILTERED_WORDS = {
    "linkedin",
    "facebook",
    "twitter",
    "instagram",
    "wp-content",
    "#",
    "galerie",
    "tmstv",
    ".pdf",
    "download",
    "student-life",
    "corporate-relations",
    "news",
    "team",
    "page",
    "wordpress",
    "wp",
    ".png",
    ".ebs",
    ".pdf",
    "actualite",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0 Safari/537.36",
    "Accept-Encoding": "gzip, deflate",  # Enable compression
    "Connection": "keep-alive",  # Reuse connections
}


class WebCrawler:
    def __init__(
        self,
        english_site,
        french_site,
        depth,
        batch_size,
        max_concurrent_requests=10,
        path=".",
    ):
        """
        Constructor for the WebCrawler class.

        Args:
            english_site (str): Base URL for the English version of the website.
            french_site (str): Base URL for the French version of the website.
            depth (int): Maximum depth of the website to crawl.
            batch_size (int): Number of pages to process in parallel.
            max_concurrent_requests (int, optional): Maximum number of concurrent requests. Defaults to 10.
            path (str, optional): Path to store the crawled HTML files. Defaults to ".".
        """

        self.english_site = english_site
        self.french_site = french_site
        self.depth = depth
        self.path = path
        self.batch_size = batch_size
        self.max_concurrent_requests = max_concurrent_requests
        self.html_dict = {}
        self.semaphore = asyncio.Semaphore(self.max_concurrent_requests)

    @staticmethod
    def get_domain(url):
        """
        Extract the domain name from a URL.

        Args:
            url (str): URL to extract the domain from.

        Returns:
            str: Domain name of the URL.
        """

        parsed = urlparse(url)
        return parsed.netloc.replace("www.", "")

    def is_valid_url(self, url, allowed_domain):
        """Checks if a URL is valid and belongs to the given domain.

        Args:
            url (str): URL to check.
            allowed_domain (str): Domain to check against.

        Returns:
            bool: True if the URL is valid and belongs to the given domain, False otherwise.

        Notes:
            This function checks if the URL contains any of the words in the FILTERED_WORDS list.
            It also checks if the URL contains any whitespace characters.
        """
        if not url or " " in url:
            return False

        # Check if the URL contains any filtered words
        url_lower = url.lower()
        if any(word in url_lower for word in FILTERED_WORDS):
            return False

        url_domain = self.get_domain(url)
        return url_domain == allowed_domain

    async def fetch_page(self, session, url):
        """
        Fetches a page and returns its HTML content and URL.

        Args:
            session (aiohttp.ClientSession): Session to use for the request.
            url (str): URL of the page to fetch.

        Returns:
            tuple: (html_content, url) if the request was successful, (None, url) otherwise.
        """

        async with self.semaphore:  # Throttle requests
            try:
                async with session.get(url, timeout=30, headers=HEADERS) as response:
                    if response.status == 200:
                        logging.info(f"Fetched: {url}")
                        return await response.text(), url
                    else:
                        logging.warning(f"Non-200 status for {url}: {response.status}")
            except Exception as e:
                logging.error(f"Error fetching {url}: {e}")
        return None, url

    async def extract_links(self, html, base_url, allowed_domain):
        """Extracts and validates links from a page."""
        soup = BeautifulSoup(html, "html.parser")
        links = set()

        for anchor in soup.find_all("a", href=True):
            link = urljoin(base_url, anchor["href"])
            if "http://" in link:
                link = link.replace("http://", "https://")
            if self.is_valid_url(link, allowed_domain):
                links.add(link.strip("/"))

        return links

    @staticmethod
    def batcher(urls, batch_size):
        """Yields batches of URLs."""
        for i in range(0, len(urls), batch_size):
            yield urls[i : i + batch_size]

    async def crawl_site(self, base_url):
        """Crawls a site up to the specified depth."""
        if not base_url:
            return set()

        visited_urls = set()
        allowed_domain = self.get_domain(base_url)
        current_depth = 0
        current_urls = {base_url}
        all_links = set()

        connector = aiohttp.TCPConnector(ssl=False)
        async with aiohttp.ClientSession(connector=connector) as session:
            while current_urls and current_depth < self.depth:
                next_urls = set()
                url_batches = list(self.batcher(list(current_urls), self.batch_size))

                for i, batch in enumerate(url_batches):
                    logging.info(
                        f"Processing batch {i + 1}/{len(url_batches)} at depth {current_depth}"
                    )
                    tasks = [self.fetch_page(session, url) for url in batch]
                    results = await asyncio.gather(*tasks)

                    for html, url in results:
                        if html and url not in visited_urls:
                            visited_urls.add(url)
                            self.html_dict[url] = html
                            links = await self.extract_links(html, url, allowed_domain)
                            next_urls.update(links)

                current_urls = next_urls - visited_urls
                all_links.update(next_urls)
                current_depth += 1
                logging.info(
                    f"Depth {current_depth}: Found {len(all_links)} total links"
                )

        return all_links

    async def save_results(self, all_links):
        """Saves the results to files."""
        os.mkdir(self.path)
        if all_links:

            with open(f"{self.path}/urls.txt", "w", encoding="utf-8") as f:
                for link in sorted(all_links):
                    f.write(f"{link}\n")
            logging.info(f"Saved {len(all_links)} unique links to urls.txt")

        with open(f"{self.path}/PAGES.pkl", "wb") as file:
            pickle.dump(self.html_dict, file)
            logging.info(
                f"Saved HTML content for {len(self.html_dict)} pages to PAGES.pkl"
            )

    async def crawl(self):
        """Runs the crawling process for both English and French sites."""
        tasks = []
        if self.english_site:
            tasks.append(self.crawl_site(self.english_site))
        if self.french_site:
            tasks.append(self.crawl_site(self.french_site))

        results = await asyncio.gather(*tasks)
        all_links = set.union(*results)

        await self.save_results(all_links)
