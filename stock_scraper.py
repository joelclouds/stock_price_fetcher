#!/usr/bin/env python3

import sys
import re
import random
import urllib.request
import gzip
import zlib as deflate
import csv
import datetime
import subprocess

from scraper_utils import *

setup_logging()

# Non std lib
try:
    import pandas
except ModuleNotFoundError:
    logging.critical("External module(s) missing")
    logging.warning("Enable the virtual environment by running: \n\t . ./venv/bin/activate")
    logging.warning("If the virtual environment is broken, redo setup by running: \n\t . setup.sh ")
    sys.exit(1)

ticker_list = []
ticker_base_url = "https://www.marketwatch.com/investing/stock/"
#ticker_price_pattern_depth_2 = r"<div class=\"intraday__data\">(.*?\n?)*</div>"
#ticker_price_pattern_depth_1 = r"<div class=\"intraday__data\">(.*?\n?)*<h2.*?>(.*?\n?)*</h2>(.*?\n?)*</div>"
ticker_price_pattern = r"<div class=\"intraday__data\">(.*?\n?)*<h2.*?>(.*?\n?)*<sup.*?>(.*?)</sup>(.*?\n?)*<bg-quote.*?>(.*?)</bg-quote>(.*?\n?)*</h2>(.*?\n?)*</div>"

if len(sys.argv) == 3:
    ticker_file_path = sys.argv[2] if sys.argv[1] == "-f" else None
    if ticker_file_path is not None:
        try:
            with open(ticker_file_path) as ticker_file:
                for entry in ticker_file.readlines():
                    ticker_list.append(re.search(r"(\w+)", entry).groups()[0])
        except FileNotFoundError:
            logging.warning(f"File '{ticker_file_path}' does not exist.")
elif len(sys.argv) == 2:
    if sys.argv[1].isalpha():
        ticker_list.append(re.search(r"(\w+)", sys.argv[1]).groups()[0])
else:
    guide()
    sys.exit(1)

# joelclouds created the csv programatically to ensure standard output
#with open("prices.csv", "w") as prices:
#    csv.writer(prices).writerow(["Datetime", "Ticker", "Currency", "Value"])

proxies = get_google_proxies()

for ticker in ticker_list:
    ticker_url = ticker_base_url + ticker

    if proxies:
        random_proxy = random.choice(proxies)
        proxy_support = urllib.request.ProxyHandler({"http" : random_proxy, "https" : random_proxy})
        opener = urllib.request.build_opener(proxy_support)
    else:
        logging.warning("NO proxies available... User IP not spoofed")
        opener = urllib.request.build_opener()

    try:
        request = urllib.request.Request(url=ticker_url, headers=get_random_headers(), data=None)
        with opener.open(request, timeout=3) as response:
            if response.headers.get("Content-Encoding") == "gzip":
                webpage = gzip.decompress(response.read()).decode("utf-8")
            elif response.headers.get("Content-Encoding") == "deflate":
                webpage = deflate.decompress(response.read()).decode("utf-8")
            else: # uncompressed bytes
                webpage = response.read().decode("utf-8")

            ticker_price_found = re.search(ticker_price_pattern, webpage).groups()
            currency = ticker_price_found[2]
            value = ticker_price_found[4]
            logging.info(f"{ticker}: {currency}{value}")
            with open("prices.csv", "a") as prices:
                csv.writer(prices).writerow([datetime.datetime.now(), ticker, currency, value])
            logging.info("CSV output file generated")

        df = pandas.read_csv("prices.csv")
        df.to_excel("prices.xlsx")
        logging.info("Excel output file generated")

        df.to_parquet("prices.parquet")
        logging.info("Parquet output file generated")

    except Exception as e:
            logging.error(e)
