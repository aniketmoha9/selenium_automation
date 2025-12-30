#!/usr/bin/env python3
"""
Comparator Module

This module compares two datasets of Salesforce project information and detects status changes.
It identifies projects with changed stages, new projects, and removed projects.
"""

import os
import json
import pandas as pd
from datetime import datetime
import logging
import glob

from src.utils.logger import get_logger

# Set up logger
logger = get_logger(__name__)

def find_latest_csv(directory):
    """
    Find the latest formatted CSV file in the specified directory.
    
    Args:
        directory (str): Directory to search for CSV files
    
    Returns:
        str: Path to the latest CSV file, or None if no CSV file found
    """
    formatted_csv_dir = directory
    
    if not os.path.exists(formatted_csv_dir):
        logger.error(f"Directory not found: {formatted_csv_dir}")
        return None
    
    csv_files = glob.glob(f"{formatted_csv_dir}/*.csv")
    
    if not csv_files:
        logger.error(f"No CSV files found in directory: {formatted_csv_dir}")
        return None
    
    # Sort files by modification time (newest first)
    csv_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    
    logger.info(f"Found latest CSV file: {csv_files[0]}")
    return csv_files[0]

def compare_csv_files(old_csv_path, new_csv_path):
    """
    Compare two CSV files and detect status changes for each project.
    
    Args:
        old_csv_path (str): Path to the old CSV file
        new_csv_path (str): Path to the new CSV file
    
    Returns:
        list: List of dictionaries containing rows with status changes
    """
    logger.info(f"Comparing CSV files: {old_csv_path} vs {new_csv_path}")
    
    # Read the CSV files
    try:
        old_df = pd.read_csv(old_csv_path)
        new_df = pd.read_csv(new_csv_path)
    except Exception as e:
        logger.error(f"Error reading CSV files: {str(e)}")
        return []
    
    # Check for empty dataframes
    if old_df.empty or new_df.empty:
        logger.warning("One or both CSV files are empty")
        return []
    
    # Ensure 'Project Name' and 'Stage' columns exist in both dataframes
    required_columns = ['Project Name', 'Stage']
    for col in required_columns:
        if col not in old_df.columns or col not in new_df.columns:
            logger.error(f"Required column '{col}' not found in one or both CSV files")
            return []
    
    # Filter out rows where Project Name is empty or NaN
    old_df = old_df.dropna(subset=['Project Name'])
    new_df = new_df.dropna(subset=['Project Name'])
    
    # Filter out rows where all columns are empty
    old_df = old_df.dropna(how='all')
    new_df = new_df.dropna(how='all')
    
    logger.info(f"After filtering: Old CSV has {len(old_df)} rows, New CSV has {len(new_df)} rows")
    
    # Set 'Project Name' as the index for both dataframes
    old_df.set_index('Project Name', inplace=True)
    new_df.set_index('Project Name', inplace=True)
    
    # Find common projects
    common_projects = set(old_df.index).intersection(set(new_df.index))
    logger.info(f"Found {len(common_projects)} common projects between the two files")
    
    # Track changes
    changes = []
    
    # Check for status changes
    for project in common_projects:
        old_status = old_df.loc[project, 'Stage']
        new_status = new_df.loc[project, 'Stage']
        
        # If status has changed
        if old_status != new_status:
            # Get the full row from the new dataframe
            row_data = new_df.loc[project].to_dict()
            
            # Add project name and old status as additional fields
            row_data['Project Name'] = project
            row_data['Previous Stage'] = old_status
            row_data['Current Stage'] = new_status
            
            # Add to the list of changes
            changes.append(row_data)
    
    # Check for new projects (in new CSV but not in old CSV)
    new_projects = set(new_df.index) - set(old_df.index)
    for project in new_projects:
        row_data = new_df.loc[project].to_dict()
        row_data['Project Name'] = project
        row_data['Previous Stage'] = 'N/A (New Project)'
        row_data['Current Stage'] = row_data['Stage']
        changes.append(row_data)
    
    # Check for removed projects (in old CSV but not in new CSV)
    removed_projects = set(old_df.index) - set(new_df.index)
    for project in removed_projects:
        row_data = old_df.loc[project].to_dict()
        row_data['Project Name'] = project
        row_data['Previous Stage'] = row_data['Stage']
        row_data['Current Stage'] = 'N/A (Project Removed)'
        changes.append(row_data)
    
    logger.info(f"Found {len(changes)} projects with status changes")
    return changes

def save_changes_to_json(changes, output_file=None):
    """
    Save detected changes to a JSON file.
    
    Args:
        changes (list): List of dictionaries containing rows with status changes
        output_file (str, optional): Path to save the JSON file.
                                    If None, a default filename with timestamp will be created.
    
    Returns:
        str: Path to the saved JSON file
    """
    if not changes:
        logger.warning("No changes to save")
        return None
    
    # Generate output filename if not provided
    if output_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = os.path.join(os.getcwd(), "data")
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(output_dir, f"status_changes_{timestamp}.json")
    
    # Save changes to JSON file
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(changes, f, indent=2)
        
        logger.info(f"Saved {len(changes)} status changes to: {output_file}")
        return output_file
    
    except Exception as e:
        logger.error(f"Error saving changes to JSON: {str(e)}")
        return None

def detect_status_changes(new_data_dir, prev_data_dir=None):
    """
    Detect status changes between a new dataset and a previous dataset.
    
    Args:
        new_data_dir (str): Directory containing the new dataset
        prev_data_dir (str, optional): Directory containing the previous dataset.
                                      If None, will attempt to find the latest dataset.
    
    Returns:
        tuple: (changes_list, changes_json_file) List of changes and path to saved JSON file
    """
    # Find the new CSV file
    new_csv_path = find_latest_csv(new_data_dir)
    if not new_csv_path:
        logger.error("Could not find new CSV file for comparison")
        return [], None
    
    # If previous data directory not specified, find the second latest CSV file
    if prev_data_dir is None:
        data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
        all_csv_files = glob.glob(os.path.join(data_dir, "**/*.csv"), recursive=True)
        # Filter out the new CSV file
        other_csv_files = [f for f in all_csv_files if f != new_csv_path]
        # Sort by modification time (newest first)
        other_csv_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        
        if not other_csv_files:
            logger.error("Could not find previous CSV file for comparison")
            return [], None
        
        old_csv_path = other_csv_files[0]
    else:
        # Find the CSV file in the previous data directory
        old_csv_path = find_latest_csv(prev_data_dir)
        if not old_csv_path:
            logger.error("Could not find previous CSV file for comparison")
            return [], None
    
    logger.info(f"Comparing new data: {new_csv_path}")
    logger.info(f"Against old data: {old_csv_path}")
    
    # Compare CSV files to detect status changes
    changes = compare_csv_files(old_csv_path, new_csv_path)
    
    # Save changes to JSON
    changes_json_file = save_changes_to_json(changes)
    
    return changes, changes_json_file
