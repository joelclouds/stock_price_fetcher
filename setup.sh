#!/usr/bin/env bash

if [ ! -d "venv" ]; then
    echo "Creating virtual environment \"venv\""
    python3 -m venv venv
fi

source ./venv/bin/activate

pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo -e "\e[1;31m Setup Failed; \e[0m \n A stable internet connection is needed to download dependencies"
    exit 1
fi
    echo -e "\e[1;33m Setup Completed \e[0m"
