#!/usr/bin/env python3
"""
Salesforce Combined Extractor

This script combines the vertical scrolling functionality from vertical_scroll_extractor.py
and the link extraction functionality from project_link_extractor.py to thoroughly extract
all project links and table data from Salesforce reports.
"""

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

def convert_json_to_csv(json_file, csv_file):
    """Convert JSON data to CSV with specified column arrangement."""
    print(f"Converting {json_file} to {csv_file}...")
    
    # Read the JSON data
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Define the column headers
    headers = [
        "Project Name", 
        "Account", 
        "Opportunity", 
        "Project Lead", 
        "Project Type", 
        "Start Date", 
        "End Date", 
        "Stage"
    ]
    
    # Define the column headers with links
    link_headers = [
        "Project Name Link", 
        "Account Link", 
        "Opportunity Link", 
        "Project Lead Link", 
        "Project Type Link", 
        "Start Date Link", 
        "End Date Link", 
        "Stage Link"
    ]
    
    # Combine headers for the CSV
    combined_headers = []
    for i in range(len(headers)):
        combined_headers.append(headers[i])
        combined_headers.append(link_headers[i])
    
    # Prepare rows for the CSV
    rows = []
    
    # Process each table in the JSON data
    for table in data:
        # Skip empty tables
        if not table.get('rows'):
            continue
        
        # Process each row in the table
        for row in table['rows']:
            # Skip empty rows
            if not row.get('cells') or len(row['cells']) < 2:
                continue
            
            # Get the cell values
            cells = row.get('cells', [])
            
            # Ensure we have enough cells
            while len(cells) < 8:
                cells.append('')
            
            # Get the links for each cell
            links = []
            for i in range(8):
                column_key = f"column_{i+1}"
                link_data = row.get('links', {}).get(column_key, [])
                if link_data and len(link_data) > 0:
                    links.append(link_data[0].get('href', ''))
                else:
                    links.append('')
            
            # Create a combined row with cell values and links interleaved
            combined_row = []
            for i in range(len(cells)):
                if i < len(cells):
                    combined_row.append(cells[i])
                else:
                    combined_row.append('')
                
                if i < len(links):
                    combined_row.append(links[i])
                else:
                    combined_row.append('')
            
            # Add the row to our collection
            rows.append(combined_row)
    
    # Create a DataFrame
    df = pd.DataFrame(rows, columns=combined_headers)
    # Drop rows with all columns empty
    df = df.dropna(how='all')
    # Save to CSV
    df.to_csv(csv_file, index=False)
    print(f"Successfully converted {json_file} to {csv_file}")
    print(f"CSV file contains {len(rows)} rows")

def extract_with_scrolling(output_dir=None, wait_time=120):
    """
    Extract content from Salesforce report with aggressive vertical scrolling and link extraction.
    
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
    json_output_file = os.path.join(output_dir, f"salesforce_data_{current_date}.json")
    csv_output_file = os.path.join(output_dir, f"salesforce_data_{current_date}.csv")
    
    # Debug log file to track extraction process
    debug_log_file = os.path.join(output_dir, f"extraction_debug_{current_date}.log")
    
    # Function to log debug information
    def log_debug(message):
        print(message)
        with open(debug_log_file, "a") as f:
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{timestamp}] {message}\n")
    
    report_url = "https://ibmsc.lightning.force.com/lightning/r/Report/00O3h000003nnj2EAA/view"
    original_url = report_url  # Store the original URL for comparison
    driver = setup_driver()
    
    try:
        # Navigate directly to the report URL
        print(f"Navigating to: {report_url}")
        driver.get(report_url)
        
        # Perform automated login instead of manual login
        if not login_to_salesforce(driver):
            print("Automated login failed. Falling back to manual login.")
            print("\n" + "="*80)
            print("MANUAL LOGIN INSTRUCTIONS")
            print("1. Log in with your credentials in the browser window that just opened")
            print("2. Wait for the report to fully load")
            print("3. Return to this terminal window and press Enter")
            print("="*80 + "\n")
            
            input("Press Enter after you've logged in and the report is fully loaded...")
        
        # Get the current URL and check if we're still on the expected page
        current_url = driver.current_url
        print(f"Current URL: {current_url}")
        
        # Check if we've been redirected to an unexpected URL
        if not (original_url in current_url or "Report" in current_url or "force.com" in current_url):
            print("WARNING: The browser has navigated to an unexpected URL.")
            print("Expected URL should contain 'Report' or 'force.com'")
            confirm = input("Do you want to continue anyway? (y/n): ")
            if confirm.lower() != 'y':
                print("Extraction aborted.")
                driver.quit()
                return
        
        # Extended wait time for the page to fully load before starting extraction
        print(f"Waiting {wait_time} seconds for the page to fully load before starting extraction...")
        time.sleep(wait_time)
        
        # Wait for any iframes to load
        print("Waiting for iframes to load...")
        time.sleep(5)
        
        # Find all iframes
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        print(f"Found {len(iframes)} iframes on the page")
        
        # Variable to store all collected data
        combined_table_data = []
        
        # Process each iframe
        for i, iframe in enumerate(iframes):
            print(f"Processing iframe {i+1}/{len(iframes)}")
            
            try:
                # Switch to the iframe
                print(f"Switching to iframe {i+1}...")
                driver.switch_to.frame(iframe)
                
                # Find scrollable containers
                scrollable_elements = driver.execute_script("""
                    function findScrollableElements() {
                        const elements = document.querySelectorAll('*');
                        const scrollable = [];
                        
                        for (let i = 0; i < elements.length; i++) {
                            const el = elements[i];
                            const style = window.getComputedStyle(el);
                            
                            if (
                                (style.overflow === 'auto' || 
                                 style.overflow === 'scroll' || 
                                 style.overflowY === 'auto' || 
                                 style.overflowY === 'scroll') &&
                                (el.scrollHeight > el.clientHeight)
                            ) {
                                scrollable.push({
                                    id: el.id,
                                    className: el.className,
                                    tagName: el.tagName,
                                    scrollHeight: el.scrollHeight,
                                    clientHeight: el.clientHeight,
                                    path: getElementPath(el)
                                });
                            }
                        }
                        
                        return scrollable;
                        
                        function getElementPath(element) {
                            if (!element) return '';
                            if (element.id) return '#' + element.id;
                            
                            let path = element.tagName.toLowerCase();
                            if (element.className) {
                                const classes = element.className.split(/\s+/).filter(c => c);
                                if (classes.length > 0) {
                                    path += '.' + classes.join('.');
                                }
                            }
                            
                            return getElementPath(element.parentElement) + ' > ' + path;
                        }
                    }
                    
                    return findScrollableElements();
                """)
                
                print(f"Found {len(scrollable_elements)} scrollable elements")
                
                # Process each scrollable element
                for s, scroll_el in enumerate(scrollable_elements):
                    print(f"Processing scrollable element {s+1}/{len(scrollable_elements)}")
                    print(f"  Tag: {scroll_el['tagName']}")
                    print(f"  Class: {scroll_el['className']}")
                    print(f"  ID: {scroll_el['id']}")
                    print(f"  Path: {scroll_el['path']}")
                    print(f"  Scroll Height: {scroll_el['scrollHeight']}, Client Height: {scroll_el['clientHeight']}")
                    
                    # Try to find this element in the DOM
                    selector = ""
                    if scroll_el['id']:
                        selector = f"document.getElementById('{scroll_el['id']}')"
                    elif scroll_el['className']:
                        class_names = scroll_el['className'].split()
                        if class_names:
                            selector = f"document.getElementsByClassName('{class_names[0]}')[{s}]"
                    
                    if selector:
                        # ----- EXTRACT COMPLETE TABLE DATA WITH ALL COLUMNS -----
                        
                        # Set to track unique rows to avoid duplicates
                        unique_rows = set()
                        all_table_data = []
                        
                        # Calculate how many scrolls we need to cover the entire height
                        total_height = scroll_el['scrollHeight']
                        client_height = scroll_el['clientHeight']
                        scroll_increment = client_height // 2  # Scroll by half a page to ensure overlap
                        
                        # ----- FIRST: EXTRACT TABLE DATA AT THE TOP -----
                        
                        # Scroll to top first - using a more robust approach
                        try:
                            driver.execute_script("""
                                (function() {
                                    const tables = document.querySelectorAll('table');
                                    if (tables.length > 0) {
                                        // Find a scrollable parent
                                        let element = tables[0];
                                        while (element && element.scrollTop === undefined) {
                                            element = element.parentElement;
                                        }
                                        if (element) {
                                            element.scrollTop = 0;
                                            return true;
                                        }
                                    }
                                    return false;
                                })();
                            """)
                            time.sleep(2)  # Increased wait time for content to load
                        except Exception as e:
                            log_debug(f"Error scrolling to top: {str(e)}")
                        
                        # Extract complete table data at the top
                        initial_table_data = driver.execute_script("""
                            function extractCompleteTableData() {
                                // Find all tables
                                const tables = document.querySelectorAll('table');
                                console.log('Found ' + tables.length + ' tables');
                                const results = [];
                                
                                for (let t = 0; t < tables.length; t++) {
                                    const table = tables[t];
                                    console.log('Processing table ' + (t+1) + ' with ID: ' + (table.id || 'no-id'));
                                    const tableResult = {
                                        id: table.id || `table_${t+1}`,
                                        className: table.className,
                                        headers: [],
                                        rows: []
                                    };
                                    
                                    // Get all headers
                                    const headerRow = table.querySelector('thead tr');
                                    if (headerRow) {
                                        const headers = headerRow.querySelectorAll('th');
                                        for (let h = 0; h < headers.length; h++) {
                                            tableResult.headers.push(headers[h].textContent.trim());
                                        }
                                        console.log('Found ' + tableResult.headers.length + ' headers');
                                    }
                                    
                                    // Get all visible rows
                                    const rows = table.querySelectorAll('tbody tr');
                                    console.log('Found ' + rows.length + ' rows in table ' + (t+1));
                                    
                                    for (let r = 0; r < rows.length; r++) {
                                        const row = rows[r];
                                        const rowData = {
                                            cells: [],
                                            links: {}
                                        };
                                        
                                        // Process each cell
                                        const cells = row.querySelectorAll('td');
                                        for (let c = 0; c < cells.length; c++) {
                                            const cell = cells[c];
                                            const cellText = cell.textContent.trim();
                                            rowData.cells.push(cellText);
                                            
                                            // Check for links in this cell
                                            const links = cell.querySelectorAll('a');
                                            if (links.length > 0) {
                                                // Store all links found in this cell
                                                const cellLinks = [];
                                                for (let l = 0; l < links.length; l++) {
                                                    const link = links[l];
                                                    cellLinks.push({
                                                        text: link.textContent.trim(),
                                                        href: link.href || '',
                                                        dataId: link.getAttribute('data-id') || ''
                                                    });
                                                }
                                                
                                                // Use the header name as the key if available
                                                const headerKey = tableResult.headers[c] || `column_${c+1}`;
                                                rowData.links[headerKey] = cellLinks;
                                            }
                                        }
                                        
                                        tableResult.rows.push(rowData);
                                    }
                                    
                                    results.push(tableResult);
                                }
                                
                                return results;
                            }
                            
                            return extractCompleteTableData();
                        """)
                        
                        # Add initial table data
                        all_table_data = initial_table_data
                        
                        # Track unique rows
                        for table in initial_table_data:
                            for row in table['rows']:
                                # Create a string representation of the row to check for uniqueness
                                row_str = json.dumps(row['cells'])
                                unique_rows.add(row_str)
                        
                        log_debug(f"  Top of table: Found {len(unique_rows)} unique rows")
                        
                        # ----- SECOND: IMPLEMENT PROGRESSIVE SCROLLING WITH DYNAMIC WAIT TIMES -----
                        
                        # Perform multiple scrolls to capture all rows
                        log_debug(f"Scrolling through {total_height} pixels in increments of {scroll_increment}...")
                        
                        # More aggressive scrolling with smaller increments to ensure we don't miss rows
                        scroll_increment = min(scroll_increment, 200)  # Use smaller increments
                        
                        # Track the last number of rows to detect when we're not finding new rows
                        last_row_count = len(unique_rows)
                        no_new_rows_count = 0
                        
                        # Start from the first increment (we already captured the top)
                        for scroll_pos in range(scroll_increment, total_height + scroll_increment, scroll_increment):
                            # Scroll to position using a more robust approach
                            try:
                                # Use a more robust scrolling method that finds scrollable containers dynamically
                                driver.execute_script(f"""
                                    (function() {{
                                        // Find all tables
                                        const tables = document.querySelectorAll('table');
                                        if (tables.length > 0) {{
                                            // Find a scrollable parent
                                            let element = tables[0];
                                            let scrollableParent = null;
                                            
                                            while (element && !scrollableParent) {{
                                                element = element.parentElement;
                                                if (element && 
                                                    (getComputedStyle(element).overflow === 'auto' || 
                                                     getComputedStyle(element).overflow === 'scroll' ||
                                                     getComputedStyle(element).overflowY === 'auto' ||
                                                     getComputedStyle(element).overflowY === 'scroll')) {{
                                                    scrollableParent = element;
                                                }}
                                            }}
                                            
                                            if (scrollableParent) {{
                                                scrollableParent.scrollTop = {scroll_pos};
                                                return true;
                                            }}
                                        }}
                                        return false;
                                    }})();
                                """)
                                
                                # Dynamic wait time - wait longer if we've been finding new rows
                                if no_new_rows_count < 3:
                                    time.sleep(2)  # Wait longer when actively finding rows
                                else:
                                    time.sleep(1)  # Standard wait time
                            except Exception as e:
                                log_debug(f"Error during scrolling to position {scroll_pos}: {str(e)}")
                                continue  # Try the next position
                            
                            # Extract table data at this scroll position
                            current_table_data = driver.execute_script("""
                                function extractCompleteTableData() {
                                    // Find all tables
                                    const tables = document.querySelectorAll('table');
                                    const results = [];
                                    
                                    for (let t = 0; t < tables.length; t++) {
                                        const table = tables[t];
                                        const tableResult = {
                                            id: table.id || `table_${t+1}`,
                                            className: table.className,
                                            headers: [],
                                            rows: []
                                        };
                                        
                                        // Get all headers
                                        const headerRow = table.querySelector('thead tr');
                                        if (headerRow) {
                                            const headers = headerRow.querySelectorAll('th');
                                            for (let h = 0; h < headers.length; h++) {
                                                tableResult.headers.push(headers[h].textContent.trim());
                                            }
                                        }
                                        
                                        // Get all visible rows
                                        const rows = table.querySelectorAll('tbody tr');
                                        for (let r = 0; r < rows.length; r++) {
                                            const row = rows[r];
                                            const rowData = {
                                                cells: [],
                                                links: {}
                                            };
                                            
                                            // Process each cell
                                            const cells = row.querySelectorAll('td');
                                            for (let c = 0; c < cells.length; c++) {
                                                const cell = cells[c];
                                                const cellText = cell.textContent.trim();
                                                rowData.cells.push(cellText);
                                                
                                                // Check for links in this cell
                                                const links = cell.querySelectorAll('a');
                                                if (links.length > 0) {
                                                    // Store all links found in this cell
                                                    const cellLinks = [];
                                                    for (let l = 0; l < links.length; l++) {
                                                        const link = links[l];
                                                        cellLinks.push({
                                                            text: link.textContent.trim(),
                                                            href: link.href || '',
                                                            dataId: link.getAttribute('data-id') || ''
                                                        });
                                                    }
                                                    
                                                    // Use the header name as the key if available
                                                    const headerKey = tableResult.headers[c] || `column_${c+1}`;
                                                    rowData.links[headerKey] = cellLinks;
                                                }
                                            }
                                            
                                            tableResult.rows.push(rowData);
                                        }
                                        
                                        results.push(tableResult);
                                    }
                                    
                                    return results;
                                }
                                
                                return extractCompleteTableData();
                            """)
                            
                            # Add new unique rows to our collection
                            new_rows_found = 0
                            for table_idx, table in enumerate(current_table_data):
                                if table_idx >= len(all_table_data):
                                    # This is a new table we haven't seen before
                                    all_table_data.append(table)
                                    new_rows_found += len(table['rows'])
                                else:
                                    # Add new rows to existing table
                                    for row in table['rows']:
                                        row_str = json.dumps(row['cells'])
                                        if row_str not in unique_rows:
                                            unique_rows.add(row_str)
                                            all_table_data[table_idx]['rows'].append(row)
                                            new_rows_found += 1
                            
                            log_debug(f"  Scroll position {scroll_pos}: Found {len(unique_rows)} unique rows so far (added {new_rows_found} new rows)")
                            
                            # Check if we found new rows
                            if len(unique_rows) > last_row_count:
                                last_row_count = len(unique_rows)
                                no_new_rows_count = 0
                            else:
                                no_new_rows_count += 1
                            
                            # If we haven't found new rows in several scrolls, try a larger jump
                            if no_new_rows_count >= 5:
                                log_debug(f"  No new rows found in {no_new_rows_count} scrolls, trying a larger jump")
                                larger_jump = scroll_pos + (scroll_increment * 5)
                                driver.execute_script(f"""
                                    (function() {{
                                        // Find all tables
                                        const tables = document.querySelectorAll('table');
                                        if (tables.length > 0) {{
                                            // Find a scrollable parent
                                            let element = tables[0];
                                            let scrollableParent = null;
                                            
                                            while (element && !scrollableParent) {{
                                                element = element.parentElement;
                                                if (element && 
                                                    (getComputedStyle(element).overflow === 'auto' || 
                                                     getComputedStyle(element).overflow === 'scroll' ||
                                                     getComputedStyle(element).overflowY === 'auto' ||
                                                     getComputedStyle(element).overflowY === 'scroll')) {{
                                                    scrollableParent = element;
                                                }}
                                            }}
                                            
                                            if (scrollableParent) {{
                                                scrollableParent.scrollTop = {larger_jump};
                                                return true;
                                            }}
                                        }}
                                        return false;
                                    }})();
                                """)
                                time.sleep(3)  # Wait longer for content to load after a big jump
                                no_new_rows_count = 0
                        
                        # ----- THIRD: TRY SCROLLING TO MULTIPLE POSITIONS NEAR THE BOTTOM -----
                        
                        # Try multiple positions near the bottom to ensure we get all rows
                        for bottom_pos in [total_height - 500, total_height - 250, total_height]:
                            try:
                                # Use a more robust scrolling method
                                driver.execute_script(f"""
                                    (function() {{
                                        // Find all tables
                                        const tables = document.querySelectorAll('table');
                                        if (tables.length > 0) {{
                                            // Find a scrollable parent
                                            let element = tables[0];
                                            let scrollableParent = null;
                                            
                                            while (element && !scrollableParent) {{
                                                element = element.parentElement;
                                                if (element && 
                                                    (getComputedStyle(element).overflow === 'auto' || 
                                                     getComputedStyle(element).overflow === 'scroll' ||
                                                     getComputedStyle(element).overflowY === 'auto' ||
                                                     getComputedStyle(element).overflowY === 'scroll')) {{
                                                    scrollableParent = element;
                                                }}
                                            }}
                                            
                                            if (scrollableParent) {{
                                                scrollableParent.scrollTop = {bottom_pos};
                                                return true;
                                            }}
                                        }}
                                        return false;
                                    }})();
                                """)
                                time.sleep(2)  # Wait longer for content to load
                            except Exception as e:
                                log_debug(f"Error during scrolling to bottom position {bottom_pos}: {str(e)}")
                                continue
                            
                            # Extract table data at this position
                            bottom_table_data = driver.execute_script("""
                                function extractCompleteTableData() {
                                    // Find all tables
                                    const tables = document.querySelectorAll('table');
                                    const results = [];
                                    
                                    for (let t = 0; t < tables.length; t++) {
                                        const table = tables[t];
                                        const tableResult = {
                                            id: table.id || `table_${t+1}`,
                                            className: table.className,
                                            headers: [],
                                            rows: []
                                        };
                                        
                                        // Get all headers
                                        const headerRow = table.querySelector('thead tr');
                                        if (headerRow) {
                                            const headers = headerRow.querySelectorAll('th');
                                            for (let h = 0; h < headers.length; h++) {
                                                tableResult.headers.push(headers[h].textContent.trim());
                                            }
                                        }
                                        
                                        // Get all visible rows
                                        const rows = table.querySelectorAll('tbody tr');
                                        for (let r = 0; r < rows.length; r++) {
                                            const row = rows[r];
                                            const rowData = {
                                                cells: [],
                                                links: {}
                                            };
                                            
                                            // Process each cell
                                            const cells = row.querySelectorAll('td');
                                            for (let c = 0; c < cells.length; c++) {
                                                const cell = cells[c];
                                                const cellText = cell.textContent.trim();
                                                rowData.cells.push(cellText);
                                                
                                                // Check for links in this cell
                                                const links = cell.querySelectorAll('a');
                                                if (links.length > 0) {
                                                    // Store all links found in this cell
                                                    const cellLinks = [];
                                                    for (let l = 0; l < links.length; l++) {
                                                        const link = links[l];
                                                        cellLinks.push({
                                                            text: link.textContent.trim(),
                                                            href: link.href || '',
                                                            dataId: link.getAttribute('data-id') || ''
                                                        });
                                                    }
                                                    
                                                    // Use the header name as the key if available
                                                    const headerKey = tableResult.headers[c] || `column_${c+1}`;
                                                    rowData.links[headerKey] = cellLinks;
                                                }
                                            }
                                            
                                            tableResult.rows.push(rowData);
                                        }
                                        
                                        results.push(tableResult);
                                    }
                                    
                                    return results;
                                }
                                
                                return extractCompleteTableData();
                            """)
                            
                            # Add new unique rows
                            new_pos_rows = 0
                            for table_idx, table in enumerate(bottom_table_data):
                                if table_idx >= len(all_table_data):
                                    # This is a new table we haven't seen before
                                    all_table_data.append(table)
                                    new_pos_rows += len(table['rows'])
                                else:
                                    # Add new rows to existing table
                                    for row in table['rows']:
                                        row_str = json.dumps(row['cells'])
                                        if row_str not in unique_rows:
                                            unique_rows.add(row_str)
                                            all_table_data[table_idx]['rows'].append(row)
                                            new_pos_rows += 1
                            
                            log_debug(f"  Position {bottom_pos}: Added {new_pos_rows} new rows, total {len(unique_rows)}")
                        
                        # ----- FOURTH: TRY KEYBOARD-BASED SCROLLING WITH MORE CAREFUL CHECKS -----
                        
                        try:
                            # Try to focus on the scrollable element
                            if scroll_el['id']:
                                element = driver.find_element(By.ID, scroll_el['id'])
                            elif scroll_el['className']:
                                class_names = scroll_el['className'].split()
                                if class_names:
                                    element = driver.find_element(By.CLASS_NAME, class_names[0])
                            
                            # Click to focus
                            element.click()
                            
                            # Scroll to top first
                            driver.execute_script(f"{selector}.scrollTop = 0;")
                            time.sleep(2)  # Wait longer for content to load
                            
                            # Use Page Down key multiple times with more careful monitoring
                            log_debug("Using keyboard to scroll through the table...")
                            actions = ActionChains(driver)
                            
                            # Estimate number of page downs needed - use more to ensure we get all data
                            num_page_downs = (total_height // client_height) * 2  # Double the estimated number
                            
                            # Track the last number of rows to detect when we're not finding new rows
                            last_keyboard_row_count = len(unique_rows)
                            keyboard_no_new_rows_count = 0
                            
                            for pg_down in range(num_page_downs):
                                # Check if we're still in the iframe before sending keyboard events
                                try:
                                    # Try a simple operation to see if we're still in the iframe
                                    driver.execute_script("return document.readyState")
                                    
                                    # Send the Page Down key
                                    actions.send_keys(Keys.PAGE_DOWN).perform()
                                    
                                    # Dynamic wait time - wait longer if we've been finding new rows
                                    if keyboard_no_new_rows_count < 3:
                                        time.sleep(1.5)  # Wait longer when actively finding rows
                                    else:
                                        time.sleep(0.8)  # Standard wait time
                                    
                                    # Check if we've navigated away by trying to access iframe-specific content
                                    tables_exist = driver.execute_script("return document.querySelectorAll('table').length > 0")
                                    if not tables_exist:
                                        log_debug("WARNING: No tables found after keyboard scrolling. May have navigated away.")
                                        # Switch back to main content to check URL
                                        driver.switch_to.default_content()
                                        current_url = driver.current_url
                                        if not (original_url in current_url or "Report" in current_url or "force.com" in current_url):
                                            log_debug(f"WARNING: Keyboard scrolling caused navigation to: {current_url}")
                                            log_debug("Aborting keyboard scrolling to prevent data loss.")
                                            break
                                        # Try to switch back to the iframe to continue
                                        try:
                                            driver.switch_to.frame(iframe)
                                        except:
                                            log_debug("Could not switch back to iframe. Aborting keyboard scrolling.")
                                            break
                                
                                except Exception as e:
                                    log_debug(f"Error during keyboard scrolling on page down {pg_down+1}: {str(e)}")
                                    log_debug("May have navigated away from iframe. Aborting keyboard scrolling.")
                                    # Try to switch back to main content
                                    try:
                                        driver.switch_to.default_content()
                                        current_url = driver.current_url
                                        log_debug(f"Current URL after error: {current_url}")
                                        if not (original_url in current_url or "Report" in current_url or "force.com" in current_url):
                                            log_debug(f"WARNING: Navigation detected to unexpected URL: {current_url}")
                                        # Try to switch back to the iframe
                                        try:
                                            driver.switch_to.frame(iframe)
                                            log_debug("Successfully switched back to iframe.")
                                        except:
                                            log_debug("Could not switch back to iframe. Continuing with data collected so far.")
                                    except:
                                        log_debug("Error switching to default content. Continuing with data collected so far.")
                                    break
                                
                                # Extract table data at this scroll position
                                keyboard_table_data = driver.execute_script("""
                                    function extractCompleteTableData() {
                                        // Find all tables
                                        const tables = document.querySelectorAll('table');
                                        const results = [];
                                        
                                        for (let t = 0; t < tables.length; t++) {
                                            const table = tables[t];
                                            const tableResult = {
                                                id: table.id || `table_${t+1}`,
                                                className: table.className,
                                                headers: [],
                                                rows: []
                                            };
                                            
                                            // Get all headers
                                            const headerRow = table.querySelector('thead tr');
                                            if (headerRow) {
                                                const headers = headerRow.querySelectorAll('th');
                                                for (let h = 0; h < headers.length; h++) {
                                                    tableResult.headers.push(headers[h].textContent.trim());
                                                }
                                            }
                                            
                                            // Get all visible rows
                                            const rows = table.querySelectorAll('tbody tr');
                                            for (let r = 0; r < rows.length; r++) {
                                                const row = rows[r];
                                                const rowData = {
                                                    cells: [],
                                                    links: {}
                                                };
                                                
                                                // Process each cell
                                                const cells = row.querySelectorAll('td');
                                                for (let c = 0; c < cells.length; c++) {
                                                    const cell = cells[c];
                                                    const cellText = cell.textContent.trim();
                                                    rowData.cells.push(cellText);
                                                    
                                                    // Check for links in this cell
                                                    const links = cell.querySelectorAll('a');
                                                    if (links.length > 0) {
                                                        // Store all links found in this cell
                                                        const cellLinks = [];
                                                        for (let l = 0; l < links.length; l++) {
                                                            const link = links[l];
                                                            cellLinks.push({
                                                                text: link.textContent.trim(),
                                                                href: link.href || '',
                                                                dataId: link.getAttribute('data-id') || ''
                                                            });
                                                        }
                                                        
                                                        // Use the header name as the key if available
                                                        const headerKey = tableResult.headers[c] || `column_${c+1}`;
                                                        rowData.links[headerKey] = cellLinks;
                                                    }
                                                }
                                                
                                                tableResult.rows.push(rowData);
                                            }
                                            
                                            results.push(tableResult);
                                        }
                                        
                                        return results;
                                    }
                                    
                                    return extractCompleteTableData();
                                """)
                                
                                # Add new unique rows
                                new_keyboard_rows = 0
                                for table_idx, table in enumerate(keyboard_table_data):
                                    if table_idx >= len(all_table_data):
                                        # This is a new table we haven't seen before
                                        all_table_data.append(table)
                                        new_keyboard_rows += len(table['rows'])
                                    else:
                                        # Add new rows to existing table
                                        for row in table['rows']:
                                            row_str = json.dumps(row['cells'])
                                            if row_str not in unique_rows:
                                                unique_rows.add(row_str)
                                                all_table_data[table_idx]['rows'].append(row)
                                                new_keyboard_rows += 1
                                
                                # Log progress with new row count
                                if new_keyboard_rows > 0:
                                    log_debug(f"  Keyboard scroll {pg_down+1}: Added {new_keyboard_rows} new rows, total {len(unique_rows)}")
                                
                                # Check if we found new rows
                                if len(unique_rows) > last_keyboard_row_count:
                                    last_keyboard_row_count = len(unique_rows)
                                    keyboard_no_new_rows_count = 0
                                else:
                                    keyboard_no_new_rows_count += 1
                                
                                # If we haven't found new rows in several scrolls, try pressing End key
                                if keyboard_no_new_rows_count >= 10:
                                    log_debug(f"  No new rows found in {keyboard_no_new_rows_count} keyboard scrolls, trying End key")
                                    actions.send_keys(Keys.END).perform()
                                    time.sleep(3)  # Wait longer for content to load after End key
                                    keyboard_no_new_rows_count = 0
                            
                            log_debug(f"  After keyboard scrolling: Found {len(unique_rows)} unique rows in total")
                        except Exception as e:
                            log_debug(f"  Error with keyboard scrolling: {str(e)}")
                        
                        # ----- FIFTH: TRY DIRECT SCROLLING TO SPECIFIC POSITIONS -----
                        
                        # Try scrolling to specific positions that might reveal more rows
                        log_debug("Trying direct scrolling to specific positions...")
                        
                        # Calculate positions at 25%, 50%, 75% and 100% of total height
                        scroll_positions = [
                            int(total_height * 0.25),
                            int(total_height * 0.5),
                            int(total_height * 0.75),
                            total_height
                        ]
                        
                        for pos in scroll_positions:
                            try:
                                # Use a more robust scrolling method
                                driver.execute_script(f"""
                                    (function() {{
                                        // Find all tables
                                        const tables = document.querySelectorAll('table');
                                        if (tables.length > 0) {{
                                            // Find a scrollable parent
                                            let element = tables[0];
                                            let scrollableParent = null;
                                            
                                            while (element && !scrollableParent) {{
                                                element = element.parentElement;
                                                if (element && 
                                                    (getComputedStyle(element).overflow === 'auto' || 
                                                     getComputedStyle(element).overflow === 'scroll' ||
                                                     getComputedStyle(element).overflowY === 'auto' ||
                                                     getComputedStyle(element).overflowY === 'scroll')) {{
                                                    scrollableParent = element;
                                                }}
                                            }}
                                            
                                            if (scrollableParent) {{
                                                scrollableParent.scrollTop = {pos};
                                                return true;
                                            }}
                                        }}
                                        return false;
                                    }})();
                                """)
                                time.sleep(2)  # Wait for content to load
                            except Exception as e:
                                log_debug(f"Error during scrolling to position {pos}: {str(e)}")
                                continue
                            
                            # Extract table data at this position
                            position_table_data = driver.execute_script("""
                                function extractCompleteTableData() {
                                    // Find all tables
                                    const tables = document.querySelectorAll('table');
                                    const results = [];
                                    
                                    for (let t = 0; t < tables.length; t++) {
                                        const table = tables[t];
                                        const tableResult = {
                                            id: table.id || `table_${t+1}`,
                                            className: table.className,
                                            headers: [],
                                            rows: []
                                        };
                                        
                                        // Get all headers
                                        const headerRow = table.querySelector('thead tr');
                                        if (headerRow) {
                                            const headers = headerRow.querySelectorAll('th');
                                            for (let h = 0; h < headers.length; h++) {
                                                tableResult.headers.push(headers[h].textContent.trim());
                                            }
                                        }
                                        
                                        // Get all visible rows
                                        const rows = table.querySelectorAll('tbody tr');
                                        for (let r = 0; r < rows.length; r++) {
                                            const row = rows[r];
                                            const rowData = {
                                                cells: [],
                                                links: {}
                                            };
                                            
                                            // Process each cell
                                            const cells = row.querySelectorAll('td');
                                            for (let c = 0; c < cells.length; c++) {
                                                const cell = cells[c];
                                                const cellText = cell.textContent.trim();
                                                rowData.cells.push(cellText);
                                                
                                                // Check for links in this cell
                                                const links = cell.querySelectorAll('a');
                                                if (links.length > 0) {
                                                    // Store all links found in this cell
                                                    const cellLinks = [];
                                                    for (let l = 0; l < links.length; l++) {
                                                        const link = links[l];
                                                        cellLinks.push({
                                                            text: link.textContent.trim(),
                                                            href: link.href || '',
                                                            dataId: link.getAttribute('data-id') || ''
                                                        });
                                                    }
                                                    
                                                    // Use the header name as the key if available
                                                    const headerKey = tableResult.headers[c] || `column_${c+1}`;
                                                    rowData.links[headerKey] = cellLinks;
                                                }
                                            }
                                            
                                            tableResult.rows.push(rowData);
                                        }
                                        
                                        results.push(tableResult);
                                    }
                                    
                                    return results;
                                }
                                
                                return extractCompleteTableData();
                            """)
                            
                            # Add new unique rows
                            new_pos_rows = 0
                            for table_idx, table in enumerate(position_table_data):
                                if table_idx >= len(all_table_data):
                                    # This is a new table we haven't seen before
                                    all_table_data.append(table)
                                    new_pos_rows += len(table['rows'])
                                else:
                                    # Add new rows to existing table
                                    for row in table['rows']:
                                        row_str = json.dumps(row['cells'])
                                        if row_str not in unique_rows:
                                            unique_rows.add(row_str)
                                            all_table_data[table_idx]['rows'].append(row)
                                            new_pos_rows += 1
                            
                            log_debug(f"  Position {pos}: Added {new_pos_rows} new rows, total {len(unique_rows)}")
                        
                        # ----- FIFTH: TRY ALTERNATIVE EXTRACTION METHOD -----
                        
                        # If we still don't have enough rows, try an alternative extraction method
                        if len(unique_rows) < 100:
                            log_debug("Trying alternative extraction method to find more rows...")
                            
                            try:
                                # This JavaScript finds all tables and extracts ALL rows, even those not currently visible
                                all_rows_data = driver.execute_script("""
                                    function extractAllTableData() {
                                        // Find all tables
                                        const tables = document.querySelectorAll('table');
                                        console.log('Found ' + tables.length + ' tables for complete extraction');
                                        const results = [];
                                        
                                        for (let t = 0; t < tables.length; t++) {
                                            const table = tables[t];
                                            console.log('Processing table ' + (t+1) + ' with ID: ' + (table.id || 'no-id'));
                                            const tableResult = {
                                                id: table.id || `table_${t+1}`,
                                                className: table.className,
                                                headers: [],
                                                rows: []
                                            };
                                            
                                            // Get all headers
                                            const headerRow = table.querySelector('thead tr');
                                            if (headerRow) {
                                                const headers = headerRow.querySelectorAll('th');
                                                for (let h = 0; h < headers.length; h++) {
                                                    tableResult.headers.push(headers[h].textContent.trim());
                                                }
                                                console.log('Found ' + tableResult.headers.length + ' headers');
                                            }
                                            
                                            // Force table to show all rows by modifying CSS if possible
                                            try {
                                                // Try to modify any height restrictions
                                                table.style.maxHeight = 'none';
                                                table.style.height = 'auto';
                                                
                                                // Try to modify any parent containers
                                                let parent = table.parentElement;
                                                for (let i = 0; i < 5 && parent; i++) {
                                                    parent.style.maxHeight = 'none';
                                                    parent.style.height = 'auto';
                                                    parent.style.overflow = 'visible';
                                                    parent = parent.parentElement;
                                                }
                                            } catch (e) {
                                                console.log('Error modifying table CSS: ' + e);
                                            }
                                            
                                            // Get ALL rows, not just visible ones
                                            const rows = table.querySelectorAll('tbody tr');
                                            console.log('Found ' + rows.length + ' total rows in table ' + (t+1));
                                            
                                            for (let r = 0; r < rows.length; r++) {
                                                const row = rows[r];
                                                const rowData = {
                                                    cells: [],
                                                    links: {}
                                                };
                                                
                                                // Process each cell
                                                const cells = row.querySelectorAll('td');
                                                for (let c = 0; c < cells.length; c++) {
                                                    const cell = cells[c];
                                                    const cellText = cell.textContent.trim();
                                                    rowData.cells.push(cellText);
                                                    
                                                    // Check for links in this cell
                                                    const links = cell.querySelectorAll('a');
                                                    if (links.length > 0) {
                                                        // Store all links found in this cell
                                                        const cellLinks = [];
                                                        for (let l = 0; l < links.length; l++) {
                                                            const link = links[l];
                                                            cellLinks.push({
                                                                text: link.textContent.trim(),
                                                                href: link.href || '',
                                                                dataId: link.getAttribute('data-id') || ''
                                                            });
                                                        }
                                                        
                                                        // Use the header name as the key if available
                                                        const headerKey = tableResult.headers[c] || `column_${c+1}`;
                                                        rowData.links[headerKey] = cellLinks;
                                                    }
                                                }
                                                
                                                tableResult.rows.push(rowData);
                                            }
                                            
                                            results.push(tableResult);
                                        }
                                        
                                        return results;
                                    }
                                    
                                    return extractAllTableData();
                                """)
                                
                                # Add new unique rows
                                new_alt_rows = 0
                                for table_idx, table in enumerate(all_rows_data):
                                    if table_idx >= len(all_table_data):
                                        # This is a new table we haven't seen before
                                        all_table_data.append(table)
                                        new_alt_rows += len(table['rows'])
                                    else:
                                        # Add new rows to existing table
                                        for row in table['rows']:
                                            row_str = json.dumps(row['cells'])
                                            if row_str not in unique_rows:
                                                unique_rows.add(row_str)
                                                all_table_data[table_idx]['rows'].append(row)
                                                new_alt_rows += 1
                                
                                log_debug(f"  Alternative method: Added {new_alt_rows} new rows, total {len(unique_rows)}")
                            except Exception as e:
                                log_debug(f"Error during alternative extraction: {str(e)}")
                        
                        # Store the data for later saving if we have rows
                        if all_table_data and any(table.get('rows') for table in all_table_data):
                            combined_table_data = all_table_data
                            log_debug(f"  Collected {len(unique_rows)} unique rows from iframe {i+1}")
            
            except Exception as e:
                print(f"Error processing iframe {i+1}: {str(e)}")
                import traceback
                traceback.print_exc()
                # Switch back to the main content in case of error
                driver.switch_to.default_content()
                continue
            
            # Switch back to the main content
            driver.switch_to.default_content()
            
            # Check if we're still on the expected page after processing the iframe
            current_url = driver.current_url
            if not (original_url in current_url or "Report" in current_url or "force.com" in current_url):
                print("WARNING: The browser has navigated to an unexpected URL while processing iframes.")
                print(f"Current URL: {current_url}")
                print("Expected URL should contain 'Report' or 'force.com'")
                confirm = input("Do you want to continue anyway? (y/n): ")
                if confirm.lower() != 'y':
                    print("Extraction aborted.")
                    break
        
        # Save the combined data to a single JSON file with date in the filename
        if combined_table_data:
            with open(json_output_file, "w") as f:
                json.dump(combined_table_data, f, indent=2)
            print(f"Saved combined table data to {json_output_file}")
            
            # Convert JSON to CSV with date in the filename
            convert_json_to_csv(json_output_file, csv_output_file)
            print(f"Saved formatted CSV data to {csv_output_file}")
        else:
            print("No data was collected from any iframe.")
    
        print(f"\nExtraction completed. Final files saved:")
        print(f"JSON: {json_output_file}")
        print(f"CSV: {csv_output_file}")
        return json_output_file, csv_output_file
    
    except Exception as e:
        print(f"Error during extraction: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Close the browser
        driver.quit()
        print("Browser closed.")

