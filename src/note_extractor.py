#!/usr/bin/env python3
"""
Note Extractor Module

This module is responsible for extracting notes from individual project pages
in Salesforce by navigating to project links from the main report.
"""

import os
import time
import json
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from dotenv import load_dotenv
from datetime import datetime
import pandas as pd
import traceback

from src.utils.logger import get_logger
from src.crawler import login_to_salesforce

# Set up logger
logger = get_logger(__name__)

def setup_driver():
    """Set up and return a configured Chrome WebDriver."""
    chrome_options = Options()
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-notifications")
    
    # Use the system-installed Chrome
    chrome_options.binary_location = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def login_to_salesforce(driver):
    """Automate the login process to Salesforce using credentials from .env file."""
    # Load environment variables
    load_dotenv()
    username = os.getenv("SALESFORCE_USERNAME")
    password = os.getenv("SALESFORCE_PASSWORD")
    
    if not username or not password:
        raise ValueError("Salesforce credentials not found in .env file")
    
    print("Attempting automated login...")
    
    try:
        # Wait for the login options to be visible
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.ID, "credsDiv"))
        )
        
        # Click on the w3id Credentials button
        w3id_button = driver.find_element(By.ID, "credsDiv")
        w3id_button.click()
        
        # Wait for the username field to be visible
        WebDriverWait(driver, 20).until(
            EC.visibility_of_element_located((By.ID, "user-name-input"))
        )
        
        # Enter username
        username_field = driver.find_element(By.ID, "user-name-input")
        username_field.clear()
        username_field.send_keys(username)
        
        # Enter password
        password_field = driver.find_element(By.ID, "password-input")
        password_field.clear()
        password_field.send_keys(password)
        
        # Click the sign-in button
        sign_in_button = driver.find_element(By.ID, "login-button")
        sign_in_button.click()
        
        # Wait for the page to load after login
        print("Waiting for page to load after login...")
        time.sleep(10)
        
        # Check if login was successful by looking for a Salesforce element
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, "iframe"))
        )
        
        print("Login successful!")
        return True
    
    except Exception as e:
        print(f"Error during login: {str(e)}")
        return False
    
def navigate_to_project_link(project_link, output_dir=None, wait_time=120):
    """
    Navigate to a specific project link and extract notes.
    
    Args:
        project_link (str): URL of the project to extract notes from
        output_dir (str, optional): Directory to save extracted data
        wait_time (int, optional): Wait time in seconds for page to load
        
    Returns:
        dict: Dictionary containing extracted notes and other project data
    """
    # Validate project link
    if not project_link or not isinstance(project_link, str):
        logger.error(f"Invalid project link: {project_link}")
        return {
            "error": f"Invalid project link: {project_link}",
            "notes": []
        }
    
    # Set up output directory
    if output_dir is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join("data", f"project_data_{timestamp}")
    
    os.makedirs(output_dir, exist_ok=True)
    logger.info(f"Saving data to: {project_link}")
    
    # Initialize result dictionary
    project_data = {
        "project_link": project_link,
        "status": None,
        "notes": [],
        "extraction_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    driver = setup_driver()
    
    try:
        # Navigate to the project link
        logger.info(f"Navigating to project link: {project_link}")
        driver.get(project_link)
        
        # Perform automated login instead of manual login
        login_to_salesforce(driver)
        
        # Get the current URL and check if we're still on the expected page
        current_url = driver.current_url
        if project_link not in current_url:
            logger.info(f"Navigating to project link again: {project_link}")
            driver.get(project_link)
        
        # Extended wait time for the page to fully load before starting extraction
        logger.info(f"Waiting {wait_time} seconds for the page to fully load before starting extraction...")
        time.sleep(wait_time / 2)  # Reduce the wait time to half, we'll use explicit waits below
        
        # Wait for any iframes to load
        logger.info("Waiting for iframes to load...")
        time.sleep(5)  # Reduced wait, we'll use explicit waits below

        # SCROLL and EXTRACT the specific span element (for Notes field)
        try:
            # Try different XPath patterns to find the Notes field
            possible_xpaths = [
                "//span[contains(text(), 'Notes')]/following-sibling::span",
                "//span[contains(@class, 'test-id__field-label') and contains(text(), 'Notes')]/following-sibling::span",
                "//span[text()='Notes']/ancestor::div[contains(@class, 'slds-form-element')]//*[contains(@class, 'slds-form-element__static')]",
                "//span[contains(text(), 'Notes')]/ancestor::*[contains(@class, 'slds-form-element')]//*[contains(@class, 'slds-form-element__static')]",
                "//div[contains(@class, 'slds-form-element')]//span[text()='Notes']/../..//span[contains(@class, 'uiOutputText')]"
            ]
            
            # Scroll down to make sure all elements are loaded
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
            time.sleep(2)
            
            notes_elem = None
            notes_value = "No notes found"
            
            # Try each XPath pattern
            for xpath in possible_xpaths:
                try:
                    logger.info(f"Trying XPath: {xpath}")
                    notes_elem = WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.XPATH, xpath))
                    )
                    if notes_elem:
                        notes_value = notes_elem.text
                        logger.info(f"Found Notes with XPath: {xpath}")
                        break
                except Exception as e:
                    logger.info(f"XPath {xpath} failed: {str(e)}")
                    continue
            
            # If we couldn't find the notes with any XPath, take a screenshot for debugging
            if not notes_elem:
                logger.warning("Could not find Notes field with any XPath pattern")
                screenshot_path = os.path.join(output_dir, "notes_not_found.png")
                driver.save_screenshot(screenshot_path)
                logger.info(f"Saved screenshot to {screenshot_path}")
                notes_value = "Notes field not found on page"
            
            logger.info(f"Extracted Notes value: {notes_value}")
            project_data["notes"] = notes_value
            return project_data
            
        except Exception as e:
            logger.error(f"Error extracting Notes value: {str(e)}")
            traceback.print_exc()
            project_data["error"] = str(e)
            project_data["notes"] = "Error extracting notes"
            return project_data
        
    except Exception as e:
        logger.error(f"Error during extraction: {str(e)}")
        traceback.print_exc()
        project_data["error"] = str(e)
        project_data["notes"] = "Error during page navigation"
        return project_data

    finally:
        # Close the browser
        driver.quit()
        logger.info("Browser closed.")
        
    return project_data

def extract_notes_for_projects(projects_with_changes):
    """
    Extract notes for multiple projects with status changes.
    
    Args:
        projects_with_changes (list): List of projects with status changes, each containing a project link
    
    Returns:
        list: List of projects with extracted notes
    """
    enriched_projects = []
    
    for project in projects_with_changes:
        project_name = project.get('Project Name', 'Unknown')
        if isinstance(project_name, float) and pd.isna(project_name):
            project_name = 'Unknown Project'
            
        logger.info(f"Processing project: {project_name}")
        
        # Get the project link from the data
        project_link = project.get('Project Name Link', None)
        
        # Check if project_link is NaN or None
        if project_link is None or (isinstance(project_link, float) and pd.isna(project_link)):
            logger.warning(f"No project link found for {project_name}")
            # Add the project without notes
            project['notes'] = []
            enriched_projects.append(project)
            continue
        
        # Log the project link we're using
        logger.info(f"Navigating to project link: {project_link}")
        
        try:
            # Navigate to the project link and extract notes
            project_data = navigate_to_project_link(project_link, wait_time=120)
            
            if project_data is None:
                logger.warning(f"No data returned for {project_name}")
                project['notes'] = []
                project['notes_extraction_error'] = "No data returned from navigation"
                enriched_projects.append(project)
                continue
                
            if 'error' in project_data:
                logger.warning(f"Error extracting notes for {project_name}: {project_data['error']}")
                project['notes_extraction_error'] = project_data['error']
            
            # Add the extracted notes to the project data
            project['notes'] = project_data.get('notes', [])
            
        except Exception as e:
            logger.error(f"Error processing project {project_name}: {str(e)}")
            traceback.print_exc()
            project['notes'] = []
            project['notes_extraction_error'] = str(e)
        
        # Add the enriched project to our list
        enriched_projects.append(project)
        
        # Wait a bit before processing the next project to avoid overwhelming the server
        time.sleep(2)
    
    return enriched_projects

# For testing purposes
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Extract notes from a Salesforce project page")
    parser.add_argument("--project-link", "-p", type=str, required=True, help="URL of the Salesforce project")
    parser.add_argument("--output-dir", "-o", type=str, help="Directory to save extracted data (default: timestamped directory)")
    parser.add_argument("--wait-time", "-w", type=int, default=120, help="Wait time in seconds for page to load (default: 120)")
    
    args = parser.parse_args()
    
    result = navigate_to_project_link(
        project_link=args.project_link,
        output_dir=args.output_dir,
        wait_time=args.wait_time
    )
    
    print("\nExtracted data summary:")
    print(f"Status: {result.get('status', 'Not found')}")
    print(f"Notes: {len(result.get('notes', []))} found")
    
    if result.get('notes'):
        print("\nNotes preview:")
        for i, note in enumerate(result['notes'][:3], 1):  # Show up to 3 notes
            print(f"\n--- Note {i} ---")
            print(f"Author: {note.get('author', 'Unknown')}")
            print(f"Time: {note.get('timestamp', 'Unknown')}")
            print(f"Content: {note.get('content', '')[:100]}...")  # Show first 100 chars
    
    if 'error' in result:
        print(f"\nError encountered: {result['error']}")
