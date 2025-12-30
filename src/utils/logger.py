#!/usr/bin/env python3
"""
Logger Module

This module provides a consistent logging configuration for the application.
It sets up loggers with appropriate formatting and handlers.
"""

import os
import logging
import sys
from datetime import datetime

def get_logger(name, log_level=logging.INFO, log_to_file=True):
    """
    Get a configured logger instance.
    
    Args:
        name (str): Name of the logger, typically __name__ of the calling module
        log_level (int): Logging level (e.g., logging.INFO, logging.DEBUG)
        log_to_file (bool): Whether to log to a file in addition to console
    
    Returns:
        logging.Logger: Configured logger instance
    """
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(log_level)
    
    # Clear any existing handlers to avoid duplicate logs
    if logger.hasHandlers():
        logger.handlers.clear()
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Add file handler if requested
    if log_to_file:
        # Create logs directory if it doesn't exist
        logs_dir = os.path.join(os.getcwd(), 'logs')
        os.makedirs(logs_dir, exist_ok=True)
        
        # Create a unique log file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d")
        log_file = os.path.join(logs_dir, f'{timestamp}_{name}.log')
        
        # Create file handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger
