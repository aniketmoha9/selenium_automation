#!/usr/bin/env python3
"""
Project Status Monitor - Main Module

This is the main entry point for the Project Status Monitor application.
It orchestrates the workflow of crawling the website, detecting status changes,
extracting notes, and sending notifications.
"""

import os
import argparse
import schedule
import time
from datetime import datetime

from src.utils.logger import get_logger
from src.utils.helpers import ensure_directory_exists, get_timestamp_str
from src.crawler import extract_with_scrolling
from src.comparator import detect_status_changes
from src.note_extractor import extract_notes_for_projects
from src.notifier import send_slack_notification, save_notification_data

# Set up logger
logger = get_logger(__name__)

def crawl_website(output_dir=None):
    """
    Crawl the Salesforce website and extract data.
    
    Args:
        output_dir (str, optional): Directory to save the extracted data
        
    Returns:
        tuple: (json_file_path, csv_file_path) Paths to the created data files
    """
    logger.info("Starting website crawl...")
    
    # Create output directory with timestamp if not provided
    if output_dir is None:
        timestamp = get_timestamp_str()
        output_dir = os.path.join(os.getcwd(), "data", f"crawl_{timestamp}")
        ensure_directory_exists(output_dir)
    
    try:
        # Run the crawler
        json_file, csv_file = extract_with_scrolling(output_dir)
        print(f"JSON: {json_file}")
        print(f"CSV: {csv_file}")
        logger.info(f"Crawl completed successfully.")
        logger.info(f"JSON data saved to: {json_file}")
        logger.info(f"CSV data saved to: {csv_file}")
        
        return json_file, csv_file
    
    except Exception as e:
        logger.error(f"Error during website crawl: {str(e)}")
        return None, None

def check_for_changes(new_data_dir, prev_data_dir=None):
    """
    Check for status changes in the data.
    
    Args:
        new_data_dir (str): Directory containing the new dataset
        prev_data_dir (str, optional): Directory containing the previous dataset
        
    Returns:
        tuple: (changes_list, changes_json_file) List of changes and path to saved JSON file
    """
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

def process_changes(projects_with_changes):
    """
    Process projects with status changes to extract additional notes.
    
    Args:
        projects_with_changes (list): List of projects with status changes
        
    Returns:
        list: List of projects with extracted notes
    """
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
        return projects_with_changes  # Return the original list without notes if extraction fails

def send_notifications(projects_with_notes):
    """
    Send notifications about status changes.
    
    Args:
        projects_with_notes (list): List of projects with status changes and notes
        
    Returns:
        bool: True if notification was sent successfully, False otherwise
    """
    if not projects_with_notes:
        logger.info("No changes to notify about")
        return False
    
    logger.info(f"Sending notifications for {len(projects_with_notes)} projects...")
    
    try:
        # Save the notification data for reference
        notification_data_file = save_notification_data(projects_with_notes)
        
        # Send notification to Slack
        result = send_slack_notification(projects_with_notes)
        
        if result:
            logger.info("Notifications sent successfully")
        else:
            logger.error("Failed to send notifications")
        
        return result
    
    except Exception as e:
        logger.error(f"Error sending notifications: {str(e)}")
        return False

def run_full_workflow():
    """
    Run the full workflow: crawl, compare, extract notes, and notify.
    """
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

def setup_scheduler(interval_hours=24):
    """
    Set up a scheduler to run the workflow at specified intervals.
    
    Args:
        interval_hours (int): Number of hours between runs
    """
    logger.info(f"Setting up scheduler to run every {interval_hours} hours")
    
    # Schedule the job
    schedule.every(interval_hours).hours.do(run_full_workflow)
    
    # Run the job once immediately
    run_full_workflow()
    
    # Keep the script running to execute scheduled jobs
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check for pending jobs every minute

def main():
    """
    Main entry point for the application.
    """
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="Project Status Monitor")
    parser.add_argument("--run-once", action="store_true", help="Run the workflow once and exit")
    parser.add_argument("--interval", type=int, default=24, help="Hours between scheduled runs")
    args = parser.parse_args()
    
    logger.info("Project Status Monitor starting...")
    
    if args.run_once:
        logger.info("Running once mode")
        run_full_workflow()
    else:
        logger.info(f"Running scheduled mode every {args.interval} hours")
        setup_scheduler(args.interval)

if __name__ == "__main__":
    main()
