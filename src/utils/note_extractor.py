import os
import time
import json
import pandas as pd
import argparse
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from datetime import datetime
import csv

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
    
def navigate_to_project_link(output_dir=None, wait_time=120, project_link=None):
    """
    Navigate to the project link and extract data.
    
    Args:
        output_dir (str, optional): Directory to save all extracted data and screenshots.
                                   If None, a default directory with timestamp will be created.
        wait_time (int, optional): Time in seconds to wait for the page to fully load before extraction.
                                  Default is 120 seconds.
    """
    # Set up output directory
    if output_dir is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = f"salesforce_data_{timestamp}"
    
    # Create the output directory
    os.makedirs(output_dir, exist_ok=True)
    print(f"Saving all data to: {output_dir}")
    
    # Generate filenames with date for final output files
    current_date = datetime.now().strftime("%Y%m%d")
    
    # Debug log file to track extraction process
    debug_log_file = os.path.join(output_dir, f"extraction_debug_{current_date}.log")
    
    
    report_url = project_link
    original_url = report_url  # Store the original URL for comparison
    driver = setup_driver()
    
    try:
        # Navigate directly to the report URL
        print(f"Navigating to: {report_url}")
        driver.get(report_url)
        
        # Perform automated login instead of manual login
        login_to_salesforce(driver)
            # print("Automated login failed. Falling back to manual login.")
            # print("\n" + "="*80)
            # print("MANUAL LOGIN INSTRUCTIONS")
            # print("1. Log in with your credentials in the browser window that just opened")
            # print("2. Wait for the report to fully load")
            # print("3. Return to this terminal window and press Enter")
            # print("="*80 + "\n")
            
            # input("Press Enter after you've logged in and the report is fully loaded...")
        
        # Get the current URL and check if we're still on the expected page
        current_url = driver.current_url
        print(f"Current URL: {current_url}")
        
        # Extended wait time for the page to fully load before starting extraction
        print(f"Waiting {wait_time} seconds for the page to fully load before starting extraction...")
        time.sleep(wait_time)
        
        # Wait for any iframes to load
        print("Waiting for iframes to load...")
        time.sleep(10)  # Reduced wait, we'll use explicit waits below

        # SCROLL and EXTRACT the specific span element (for Notes field)
        try:
            # Scroll down the page to trigger lazy loading if needed
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

            # Find the Notes label and corresponding value using XPath
            notes_xpath = (
                "//span[contains(@class, 'test-id__field-label') and normalize-space(text())='Notes']"
                "/ancestor::dt/following-sibling::dd//span[contains(@class, 'test-id__field-value')]//lightning-formatted-text"
            )
            notes_elem = WebDriverWait(driver, 30).until(
                EC.visibility_of_element_located((By.XPATH, notes_xpath))
            )
            notes_value = notes_elem.text
            print(f"Extracted Notes value: {notes_value}")
            # Optionally, save to file
            with open(os.path.join(output_dir, f"extracted_notes_value_{current_date}.txt"), "w") as f:
                f.write(notes_value)
        except Exception as ex:
            print(f"Could not extract the Notes value: {ex}")
        
    except Exception as e:
        print(f"Error during extraction: {str(e)}")
        import traceback
        traceback.print_exc()

    finally:
        # Close the browser
        driver.quit()
        print("Browser closed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract data from Salesforce reports")
    parser.add_argument("--project-link", "-p", type=str, required=True, help="URL of the Salesforce report")
    parser.add_argument("--output-dir", "-o", type=str, help="Directory to save extracted data (default: timestamped directory)")
    args = parser.parse_args()
    
    navigate_to_project_link(output_dir=args.output_dir, wait_time=120, project_link=args.project_link)
