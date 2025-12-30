#!/usr/bin/env python3
"""
Configuration Module

This module contains configuration settings for the Project Status Monitor application.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Salesforce settings
SALESFORCE_URL = "https://ibmsc.lightning.force.com/lightning/r/Report/00O3h000003nnj2EAA/view"
SELENIUM_WAIT_TIME = 120  # Seconds to wait for page elements to load

# Data storage settings
DATA_DIR = os.path.join(os.getcwd(), "data")
LOGS_DIR = os.path.join(os.getcwd(), "logs")

# Scheduling settings
DEFAULT_INTERVAL_HOURS = 24  # Default interval for scheduled runs

# Notification settings
SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")
SLACK_CHANNEL_ID = os.getenv("SLACK_CHANNEL_ID", "")

# Browser settings
CHROME_BINARY_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
BROWSER_WINDOW_SIZE = "1920,1080"
