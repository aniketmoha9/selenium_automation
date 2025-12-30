#!/usr/bin/env python3
"""
Helpers Module

This module provides common utility functions used across the application.
"""

import os
import json
import glob
from datetime import datetime

from src.utils.logger import get_logger

# Set up logger
logger = get_logger(__name__)

def ensure_directory_exists(directory_path):
    """
    Ensure that a directory exists, creating it if necessary.
    
    Args:
        directory_path (str): Path to the directory to ensure exists
        
    Returns:
        str: The absolute path to the directory
    """
    # Get absolute path
    abs_path = os.path.abspath(directory_path)
    
    # Create the directory if it doesn't exist
    if not os.path.exists(abs_path):
        logger.info(f"Creating directory: {abs_path}")
        os.makedirs(abs_path, exist_ok=True)
    
    return abs_path

def get_timestamp_str(format_str="%Y%m%d_%H%M%S"):
    """
    Get a formatted timestamp string.
    
    Args:
        format_str (str): Format string for the timestamp
        
    Returns:
        str: Formatted timestamp string
    """
    return datetime.now().strftime(format_str)

def find_files_by_extension(directory, extension, recursive=False):
    """
    Find all files with a specific extension in a directory.
    
    Args:
        directory (str): Directory to search in
        extension (str): File extension to search for (without the dot)
        recursive (bool): Whether to search recursively
        
    Returns:
        list: List of file paths matching the extension
    """
    if not os.path.exists(directory):
        logger.warning(f"Directory not found: {directory}")
        return []
    
    search_pattern = os.path.join(directory, f"**/*.{extension}" if recursive else f"*.{extension}")
    files = glob.glob(search_pattern, recursive=recursive)
    
    # Sort by modification time (newest first)
    files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    
    return files

def load_json_file(file_path):
    """
    Load and parse a JSON file.
    
    Args:
        file_path (str): Path to the JSON file
        
    Returns:
        dict or list: Parsed JSON data, or None if loading fails
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading JSON file {file_path}: {str(e)}")
        return None

def save_json_file(data, file_path, indent=2):
    """
    Save data to a JSON file.
    
    Args:
        data (dict or list): Data to save
        file_path (str): Path to save the JSON file
        indent (int): Indentation level for the JSON file
        
    Returns:
        bool: True if saving was successful, False otherwise
    """
    try:
        # Ensure the directory exists
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent)
        
        logger.info(f"Saved JSON data to {file_path}")
        return True
    except Exception as e:
        logger.error(f"Error saving JSON file {file_path}: {str(e)}")
        return False

def get_file_age_in_days(file_path):
    """
    Get the age of a file in days.
    
    Args:
        file_path (str): Path to the file
        
    Returns:
        float: Age of the file in days, or -1 if the file doesn't exist
    """
    if not os.path.exists(file_path):
        return -1
    
    file_mtime = os.path.getmtime(file_path)
    file_datetime = datetime.fromtimestamp(file_mtime)
    current_datetime = datetime.now()
    
    # Calculate the difference in days
    age_in_days = (current_datetime - file_datetime).total_seconds() / (60 * 60 * 24)
    
    return age_in_days
