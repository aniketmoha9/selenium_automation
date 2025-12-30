# Project Status Monitor - Workflow Guide

## Overview

This document explains the workflow and execution flow of the `main.py` file, which orchestrates the entire process of monitoring project statuses in Salesforce, detecting changes, and sending notifications to Slack.

The application performs four main steps:
1. **Website Crawling**: Extract tabular data from Salesforce
2. **Status Comparison**: Detect changes between current and previous data
3. **Note Extraction**: Visit individual project pages to extract notes
4. **Notification**: Send formatted updates to Slack

## Execution Modes

The application supports two execution modes:

- **Single Run Mode**: Execute the workflow once and exit
  ```bash
  python main.py --run-once
  ```

- **Scheduled Mode**: Run the workflow at regular intervals
  ```bash
  # Default: every 24 hours
  python main.py
  
  # Custom interval (e.g., every 6 hours)
  python main.py --interval 6
  ```

## Detailed Workflow

### 1. Entry Point: `main()`

The `main()` function serves as the application's entry point:

```python
def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Project Status Monitor")
    parser.add_argument("--run-once", action="store_true", help="Run the workflow once and exit")
    parser.add_argument("--interval", type=int, default=24, help="Hours between scheduled runs")
    args = parser.parse_args()
    
    logger.info("Project Status Monitor starting...")
    
    if args.run-once:
        logger.info("Running once mode")
        run_full_workflow()
    else:
        logger.info(f"Running scheduled mode every {args.interval} hours")
        setup_scheduler(args.interval)
```

This function:
- Parses command-line arguments to determine the execution mode
- Logs the application startup
- Executes either a single run or sets up scheduled execution

### 2. Scheduler Setup: `setup_scheduler()`

For scheduled execution, this function configures a recurring task:

```python
def setup_scheduler(interval_hours=24):
    logger.info(f"Setting up scheduler to run every {interval_hours} hours")
    
    # Schedule the job
    schedule.every(interval_hours).hours.do(run_full_workflow)
    
    # Run the job once immediately
    run_full_workflow()
    
    # Keep the script running to execute scheduled jobs
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check for pending jobs every minute
```

This function:
- Schedules `run_full_workflow()` to execute at the specified interval
- Runs the workflow immediately upon startup
- Maintains an infinite loop to check for pending scheduled tasks

### 3. Main Workflow: `run_full_workflow()`

The core workflow function coordinates all steps of the process:

```python
def run_full_workflow():
    logger.info("Starting full workflow...")
    
    # Create a timestamped output directory for this run
    timestamp = get_timestamp_str()
    output_dir = os.path.join(os.getcwd(), "data", f"run_{timestamp}")
    ensure_directory_exists(output_dir)
    
    # Step 1: Crawl the website
    json_file, csv_file = crawl_website(output_dir)
    if not csv_file:
        logger.error("Website crawl failed, aborting workflow")
        return
    
    # Step 2: Check for changes
    changes, changes_file = check_for_changes(output_dir)
    if not changes:
        logger.info("No changes detected, workflow complete")
        return
    
    # Step 3: Process changes to extract notes
    enriched_projects = process_changes(changes)
    
    # Step 4: Send notifications
    send_notifications(enriched_projects)
    
    logger.info("Workflow completed successfully")
```

This function:
- Creates a timestamp-based output directory
- Executes each step sequentially with fail-safe checks
- Logs the progress throughout the workflow

### 4. Website Crawling: `crawl_website()`

```python
def crawl_website(output_dir=None):
    logger.info("Starting website crawl...")
    
    # Create output directory with timestamp if not provided
    if output_dir is None:
        timestamp = get_timestamp_str()
        output_dir = os.path.join(os.getcwd(), "data", f"crawl_{timestamp}")
        ensure_directory_exists(output_dir)
    
    try:
        # Run the crawler
        json_file, csv_file = extract_with_scrolling(output_dir)
        
        logger.info(f"Crawl completed successfully.")
        logger.info(f"JSON data saved to: {json_file}")
        logger.info(f"CSV data saved to: {csv_file}")
        
        return json_file, csv_file
    
    except Exception as e:
        logger.error(f"Error during website crawl: {str(e)}")
        return None, None
```

This function:
- Creates an output directory if not provided
- Calls `extract_with_scrolling()` to scrape the Salesforce website
- Returns paths to the extracted JSON and CSV files
- Handles exceptions during the crawling process

### 5. Status Comparison: `check_for_changes()`

```python
def check_for_changes(new_data_dir, prev_data_dir=None):
    logger.info("Checking for status changes...")
    
    try:
        # Detect status changes between datasets
        changes, changes_file = detect_status_changes(new_data_dir, prev_data_dir)
        
        if changes:
            logger.info(f"Found {len(changes)} projects with status changes")
            logger.info(f"Changes saved to: {changes_file}")
        else:
            logger.info("No status changes detected")
        
        return changes, changes_file
    
    except Exception as e:
        logger.error(f"Error checking for status changes: {str(e)}")
        return [], None
```

This function:
- Calls `detect_status_changes()` to compare new data with previous data
- Returns a list of changed projects and the path to the saved changes file
- Handles exceptions during the comparison process

### 6. Note Extraction: `process_changes()`

```python
def process_changes(projects_with_changes):
    if not projects_with_changes:
        logger.info("No changes to process")
        return []
    
    logger.info(f"Processing {len(projects_with_changes)} projects with status changes...")
    
    try:
        # Extract notes for each project with status changes
        enriched_projects = extract_notes_for_projects(projects_with_changes)
        
        logger.info(f"Processed {len(enriched_projects)} projects")
        return enriched_projects
    
    except Exception as e:
        logger.error(f"Error processing changes: {str(e)}")
        return projects_with_changes  # Return original list without notes if extraction fails
```

This function:
- Extracts notes for each project with status changes
- Returns an enriched list of projects with notes
- Gracefully handles extraction failures

### 7. Notification: `send_notifications()`

```python
def send_notifications(projects):
    if not projects:
        logger.info("No projects to notify about")
        return
    
    logger.info(f"Sending notifications for {len(projects)} projects...")
    
    try:
        # Format and send Slack notifications
        send_slack_notifications(projects)
        
        logger.info("Notifications sent successfully")
    
    except Exception as e:
        logger.error(f"Error sending notifications: {str(e)}")
```

This function:
- Formats and sends Slack notifications for projects with changes
- Logs the notification status
- Handles exceptions during the notification process

## Helper Functions

### Timestamp Generation: `get_timestamp_str()`

```python
def get_timestamp_str():
    """Generate a timestamp string in the format YYYYMMDD_HHMMSS"""
    return datetime.now().strftime("%Y%m%d_%H%M%S")
```

### Directory Creation: `ensure_directory_exists()`

```python
def ensure_directory_exists(directory):
    """Create directory if it doesn't exist"""
    if not os.path.exists(directory):
        os.makedirs(directory)
        logger.info(f"Created directory: {directory}")
```

## Data Flow

1. **Input**: Salesforce website with tabular project data
2. **Intermediate Data**:
   - JSON and CSV files with extracted project data
   - Changes file with detected status changes
   - Enriched project data with extracted notes
3. **Output**: Slack notifications with formatted project updates

## Error Handling

The application implements robust error handling:
- Each major function is wrapped in try-except blocks
- Errors are logged with detailed messages
- The workflow continues where possible or gracefully exits when critical errors occur

## Running the Application

### Prerequisites

- Python 3.7+
- Required packages installed (`requirements.txt`)
- Configuration file with credentials (`.env`)

### Command Examples

Run once and exit:
```bash
python main.py --run-once
```

Run with default scheduling (every 24 hours):
```bash
python main.py
```

Run with custom scheduling interval:
```bash
python main.py --interval 6  # Run every 6 hours
```

## Logging

The application logs all activities to both console and file:
- Log files are stored in the `logs` directory
- Log level can be configured in the `.env` file
- Each run creates detailed logs for troubleshooting
