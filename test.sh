#!/bin/bash

# Test 1: Help/Usage
echo "=== Test 1: Help/Usage ==="
python stock_scraper.py
echo ""

# Test 2: Single Ticker (Apple)
echo "=== Test 2: Single Ticker (AAPL) ==="
# Clear previous results
rm -f prices.csv prices.xlsx prices.parquet
python stock_scraper.py AAPL
echo ""

# Show CSV output after single ticker test
echo "=== Contents of prices.csv after AAPL test ==="
cat prices.csv
echo ""

# Test 3: File Input (if ticker_list.txt exists and has content)
if [ -f ticker_list.txt ] && [ -s ticker_list.txt ]; then
    echo "=== Test 3: File Input (-f ticker_list.txt) ==="
    # Clear previous results
    rm -f prices.csv prices.xlsx prices.parquet
    python stock_scraper.py -f ticker_list.txt
    echo ""
else
    echo "=== Test 3 Skipped: ticker_list.txt not found or empty ==="
    echo ""
fi

# Test 4: Invalid Ticker
echo "=== Test 4: Invalid Ticker (INVALIDTICKER) ==="
# Clear previous results
rm -f prices.csv prices.xlsx prices.parquet
python stock_scraper.py INVALIDTICKER
echo ""

# Show final state of output files (if any exist)
echo "=== Final Output Files in Directory ==="
ls -la prices.*
