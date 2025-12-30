# Web Scraping and Monitoring System

This project implements an automated web scraping system that monitors a website with tabular data, detects status changes, extracts additional information from linked pages, and sends notifications to a Slack channel.

## Process Flow

1. **Web Crawling**: Periodically scrape a target website containing tabular data
2. **Status Comparison**: Compare the latest crawl with previous data to identify status changes
3. **Note Extraction**: For rows with status changes, visit individual project links to extract notes
4. **Notification**: Send formatted updates to a Slack channel via API

## Setup Instructions

### Prerequisites

- Python 3.9 or higher
- Chrome browser (for Selenium WebDriver)
- Salesforce account credentials
- Slack workspace with a bot token and channel

### Environment Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd CE-DASHBOARD-UPDATER
   ```

2. **Create a virtual environment**:
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**:
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```
   - On Windows:
     ```bash
     venv\Scripts\activate
     ```

4. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Configure environment variables**:
   - Copy the template.env file to .env:
     ```bash
     cp template.env .env
     ```
   - Edit the .env file with your credentials:
     ```
     SALESFORCE_USERNAME="your_salesforce_username"
     SALESFORCE_PASSWORD="your_salesforce_password"
     SLACK_BOT_TOKEN="your_slack_bot_token"
     SLACK_CHANNEL_ID="your_slack_channel_id"
     ```

### Directory Structure

Ensure the following directories exist (they will be created automatically if they don't):
```
CE-DASHBOARD-UPDATER/
├── data/         # For storing crawled data
└── logs/         # For application logs
```

## Running the Application

The application can be run in two modes:

### Single Run Mode

To execute the workflow once and exit:
```bash
python main.py --run-once
```

### Scheduled Mode

To run the workflow at regular intervals:
```bash
# Default: every 24 hours
python main.py

# Custom interval (e.g., every 6 hours)
python main.py --interval 6
```

## File Structure

### Root Directory
- `main.py`: Entry point for the application that orchestrates the entire workflow
- `config.py`: Configuration settings for the application (URLs, API keys, scheduling)
- `.env`: Environment variables (API keys, credentials, etc.)
- `requirements.txt`: Project dependencies

### Source Code (`src/`)
- `crawler.py`: Contains functionality to scrape the target website and extract table data
- `comparator.py`: Implements logic to compare new and old data to identify status changes
- `note_extractor.py`: Handles visiting project links and extracting notes from web pages
- `notifier.py`: Manages formatting and sending notifications to Slack

### Utilities (`src/utils/`)
- `logger.py`: Logging configuration and utility functions
- `helpers.py`: Common helper functions used across the application

### Data Storage (`data/`)
- Directory to store crawled data (like JSON files) for comparison between runs

### Logs (`logs/`)
- Storage for application logs to track execution and troubleshoot issues

## Troubleshooting

- **Selenium WebDriver Issues**: If you encounter issues with Chrome WebDriver, ensure you have the latest version of Chrome installed.
- **Authentication Failures**: Verify your Salesforce credentials in the .env file.
- **Slack Notification Errors**: Confirm that your Slack bot token has the necessary permissions and the channel ID is correct.

## Integration

This system can be integrated with existing infrastructure by:
1. Configuring the crawler to target the specific website
2. Customizing the comparator logic for your specific status indicators
3. Adjusting the note extractor to match the structure of linked pages
4. Setting up Slack webhooks or API tokens for notifications
