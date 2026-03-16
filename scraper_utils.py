#/usr/bin/env python3

import logging
import random
import sys
import re
import urllib.request
#import gzip
#import zlib as deflate
import csv
import time
import threading

def setup_logging():
    log_format = logging.Formatter(fmt="-"*30 + "%(asctime)s" + "-"*30 + "\n %(levelname)8s <%(filename)30s:%(lineno)d>: %(message)s\n\n")

    terminal_log_fptr = logging.StreamHandler(sys.stderr)
    debug_log_fptr = logging.FileHandler(filename="debug.log")
    general_log_fptr = logging.FileHandler(filename="general.log")

    terminal_log_fptr.setFormatter(log_format)
    debug_log_fptr.setFormatter(log_format)
    general_log_fptr.setFormatter(log_format)

    terminal_log_fptr.setLevel(logging.INFO)
    debug_log_fptr.setLevel(logging.DEBUG)
    general_log_fptr.setLevel(logging.INFO)

#    add log fptrs to the "root" logger
    logging.getLogger().setLevel(logging.DEBUG)
    logging.getLogger().addHandler(terminal_log_fptr)
    logging.getLogger().addHandler(debug_log_fptr)
    logging.getLogger().addHandler(general_log_fptr)

def guide():
    """
    Displays a comprehesive guide to using the scraper.
    """
    print("Usage:")
    print("\n 1.To get a single stock, run:")
    print("./stock_scraper.py <ticker eg. AAPL>")
    print("\n 2.To get a whole list of stocks(straight from an input file), run:")
    print("./stock_scraper.py -f <path/to/tickers.txt")
    return 0

def get_random_headers():
    """
    Returns a realistic set of HTTP headers using only stdlib.
    """
    # Common User Agents
    user_agents = [
        # Chrome on Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
        # Chrome on macOS
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
        # Firefox on Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:130.0) Gecko/20100101 Firefox/130.0",
        # Safari on macOS
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
        # Edge on Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36 Edg/129.0.0.0",
        # Mobile Chrome (Android)
        "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Mobile Safari/537.36",
        # Mobile Safari (iOS)
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
    ]

    # Common Accept values
    accept_values = [
        "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
    ]

    # Common Accept-Language values (US/UK/CA/AU dominate traffic)
    accept_lang_values = [
        "en-US,en;q=0.9",
        "en-GB,en;q=0.9",
        "en-CA,en;q=0.9",
        "en-AU,en;q=0.9",
        "en;q=0.9"
    ]

    headers = {
        "User-Agent": random.choice(user_agents),
        "Accept": random.choice(accept_values),
        "Accept-Language": random.choice(accept_lang_values),
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }

    headers["DNT"] = "1" if random.random() > 0.2 else "0"

    return headers

class Proxy(object):
    """
    The blueprint for a proxy object with uniform validation baked in
    """
    def __init__(self, ip_address, port, **kwargs):
        self.ip_address = ip_address
        self.port = port
        self.code = kwargs.get('code', None)
        self.country = kwargs.get('country', None)
        self.anonymity = kwargs.get('anonymity', None)
        self.google = kwargs.get('google', None)
        self.https = kwargs.get('https', None)
        self.last_checked = kwargs.get('last_checked', None)

    def __repr__(self):
        return "http://" + self.ip_address + ":"  + self.port

    def is_valid(self):
        logging.debug(f"Validating {self}")
        proxy_support = urllib.request.ProxyHandler({"http" : f"{self}", "https" : f"{self}"})

        # build a new opener that adds handlers
        opener = urllib.request.build_opener(proxy_support)

        try:
            request = urllib.request.Request(url='https://www.marketwatch.com/investing/stock/', headers=get_random_headers(), data=None)
            with opener.open(request, timeout=5) as f:
                logging.debug(f"{f.status}; {self} is valid")
                return (f.status == 200)
        except Exception as e:
                logging.debug(e)
                return False

def check_validity(proxy_object, valid_proxies):
    if proxy_object.https == "yes" and re.match(r"(elite proxy)|(anonymous)", proxy_object.anonymity):
        if proxy_object.is_valid():
            logging.debug(f"{proxy_object} is valid")
            valid_proxies.append(proxy_object.__repr__())

def get_google_proxies ():
    valid_proxies = []

    # static webpage url with proxy table
    proxy_table_url = "https://free-proxy-list.net/en/"#"google-proxy.html"

    try:
        with urllib.request.urlopen(proxy_table_url) as response:
            if response.status != 200:
                logging.critical("Failed to scrape a fresh list of proxies")
                return valid_proxies

            if response.headers.get("Content-Encoding") == "gzip":
                webpage = gzip.decompress(response.read()).decode("utf-8")
            elif response.headers.get("Content-Encoding") == "deflate":
                webpage = deflate.decompress(response.read()).decode("utf-8")
            else: # uncompressed bytes
                webpage = response.read().decode("utf-8")

            proxy_table_pattern = r"<table class=\"table.+>.*?</table>"
            proxy_table_found = re.search(proxy_table_pattern, webpage).group()
            logging.debug(f"Proxy Table pattern has been found; \n Here it is: \n{proxy_table_found} \n")

            proxy_entry_pattern = r"<tr><td.*?>(.*?)</td><td.*?>(.*?)</td><td.*?>(.*?)</td><td.*?>(.*?)</td><td.*?>(.*?)</td><td.*?>(.*?)</td><td.*?>(.*?)</td><td.*?>(.*?)</td></tr>"
            proxy_entries = re.findall(proxy_entry_pattern, proxy_table_found)
            logging.debug(f"Proxy entries: \n{proxy_entries}")

#            for entry in proxy_entries:
#                proxy_object = Proxy(ip_address=entry[0], port=entry[1], code=entry[2], country=entry[3], anonymity=entry[4], google=entry[5], https=entry[6], last_checked=entry[7])
#                if proxy_object.https == "yes" and re.match(r"(elite proxy)|(anonymous)", proxy_object.anonymity):
#                    if proxy_object.is_valid():
#                        logging.debug(f"{proxy_object} is valid")
#                        valid_proxies.append(proxy_object)

#            threaded version 13.169436931610107 secs
            proxy_objects = [Proxy(ip_address=entry[0], port=entry[1], code=entry[2], country=entry[3], anonymity=entry[4], google=entry[5], https=entry[6], last_checked=entry[7]) for entry in proxy_entries]
            coroutines = [threading.Thread(group=None, target=check_validity, args=(proxy_object, valid_proxies)) for proxy_object in proxy_objects]

            for coroutine in coroutines:
                coroutine.daemon = True
                coroutine.start()

            [coroutine.join() for coroutine in coroutines]

            logging.info(f"Saving {len(valid_proxies)} Valid Proxies to proxies.csv")
            with open("proxies.csv", 'w') as proxy_list:
                csv.writer(proxy_list).writerows([valid_proxies])
            with open("proxies.csv", 'r') as proxy_list:
                list(map(logging.info, csv.reader(proxy_list)))

    except Exception as e:
        logging.critical(f"Error {e};\n\t Check that the url & your internet connection are healthy and try again")
        return valid_proxies

    return valid_proxies

