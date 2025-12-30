#!/usr/bin/env python3
"""
Notifier Module

This module is responsible for formatting and sending notifications about
status changes to a Slack channel via the Slack API.
"""

import os
import json
import time
from datetime import datetime
from dotenv import load_dotenv
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from src.utils.logger import get_logger

# Set up logger
logger = get_logger(__name__)

def initialize_slack():
    """
    Initialize Slack API configuration by loading environment variables.
    
    Returns:
        tuple: (WebClient, channel_id) Slack client and channel ID
    """
    # Load environment variables
    load_dotenv()
    
    # Get Slack token from environment
    slack_token = os.getenv("SLACK_BOT_TOKEN")
    
    if not slack_token:
        logger.error("Slack Bot Token not found in environment variables (SLACK_BOT_TOKEN)")
        return None, None
    
    # Get channel ID from environment
    channel_id = os.getenv("SLACK_CHANNEL_ID")
    
    if not channel_id:
        logger.error("Slack Channel ID not found in environment variables (SLACK_CHANNEL_ID)")
        return None, None
    
    # Initialize Slack client
    client = WebClient(token=slack_token)
    
    # Test connection
    try:
        auth_result = client.auth_test()
        logger.info(f"Connected to Slack as {auth_result['user']} in team {auth_result['team']}")
        
        # Get channel name for logging
        channel_name = get_channel_name(client, channel_id)
        logger.info(f"Using Slack channel: {channel_name} ({channel_id})")
        
        return client, channel_id
    
    except SlackApiError as e:
        logger.error(f"Error connecting to Slack: {e.response['error']}")
        return None, None

def get_channel_name(client, channel_id):
    """
    Get the name of a channel from its ID.
    
    Args:
        client: Slack WebClient instance
        channel_id: ID of the channel
        
    Returns:
        str: Name of the channel or None if not found
    """
    try:
        # Check if it's a channel ID
        if channel_id.startswith("C"):
            result = client.conversations_info(channel=channel_id)
            return f"#{result['channel']['name']}"
        # Check if it's a direct message ID
        elif channel_id.startswith("D"):
            return "Direct Message"
        else:
            return channel_id
    except SlackApiError as e:
        logger.error(f"Error getting channel name: {e.response['error']}")
        return channel_id

def format_blocks_for_slack(projects_with_changes):
    """
    Format project changes into Slack message blocks.
    
    Args:
        projects_with_changes (list): List of dictionaries with project changes
        
    Returns:
        list: Formatted Slack message blocks
    """
    # Skip if no changes
    if not projects_with_changes:
        logger.warning("No changes to format for Slack message")
        return None
    
    # Ensure all values in projects_with_changes are serializable
    import pandas as pd
    import json
    import numpy as np
    
    # Helper function to make values JSON serializable
    def make_serializable(obj):
        if isinstance(obj, (pd.DataFrame, pd.Series)):
            return obj.to_dict()
        elif pd.isna(obj):
            return None
        elif isinstance(obj, np.ndarray):
            return obj.tolist() if obj.size > 0 else []
        elif isinstance(obj, (int, float, str, bool, list, dict, tuple)) and not pd.isna(obj):
            return obj
        else:
            return str(obj)
    
    # Convert projects to serializable format
    serializable_projects = []
    for project in projects_with_changes:
        serializable_project = {}
        for key, value in project.items():
            serializable_project[key] = make_serializable(value)
        serializable_projects.append(serializable_project)
    
    # Count changes by type
    status_changes = [p for p in serializable_projects if p.get('Previous Stage') != 'N/A (New Project)' 
                     and p.get('Current Stage') != 'N/A (Project Removed)']
    new_projects = [p for p in serializable_projects if p.get('Previous Stage') == 'N/A (New Project)']
    removed_projects = [p for p in serializable_projects if p.get('Current Stage') == 'N/A (Project Removed)']
    
    # Create header section
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "🔄 Project Status Update Report"
            }
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Status update as of {timestamp}*"
            }
        },
        {
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": f"*Status Changes:* {len(status_changes)}"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*New Projects:* {len(new_projects)}"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*Removed Projects:* {len(removed_projects)}"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*Total Updates:* {len(projects_with_changes)}"
                }
            ]
        },
        {
            "type": "divider"
        }
    ]
    
    # Add status changes
    if status_changes:
        blocks.append({
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "📊 Status Changes"
            }
        })
        
        for project in status_changes:
            project_name = project.get('Project Name', 'Unknown Project')
            prev_stage = project.get('Previous Stage', 'Unknown')
            current_stage = project.get('Current Stage', 'Unknown')
            
            # Get additional project details
            project_link = project.get('Project Name Link', '')
            project_lead = project.get('Project Lead', 'Unknown')
            project_type = project.get('Project Type', 'Unknown')
            start_date = project.get('Start Date', 'Unknown')
            end_date = project.get('End Date', 'Unknown')
            
            # Create project details text
            details_text = (
                f"*Project Details:*\n"
                f"• *Lead:* {project_lead}\n"
                f"• *Type:* {project_type}\n"
                f"• *Timeline:* {start_date} to {end_date}\n"
                f"• *Status:* Changed from *{prev_stage}* to *{current_stage}*\n"
            )
            
            # Add project link to text if available
            link_text = ""
            if project_link:
                link_text = f"• *Project Link:* <{project_link}|View in Salesforce>\n"
                details_text = details_text.replace("*Project Details:*\n", f"*Project Details:*\n{link_text}")
            
            # Format notes if available
            notes_text = ""
            if project.get('notes'):
                notes = project.get('notes')
                if isinstance(notes, str):
                    # Handle case where notes is a string
                    notes_text = f"\n*Notes:*\n{notes[:300]}{'...' if len(notes) > 300 else ''}"
                elif isinstance(notes, list) and len(notes) > 0:
                    # Handle case where notes is a list of note objects
                    notes_text = "\n\n*Recent Notes:*\n"
                    for note in notes[:3]:  # Only show up to 3 most recent notes
                        if isinstance(note, dict):
                            author = note.get('author', 'Unknown')
                            timestamp = note.get('timestamp', 'Unknown')
                            content = note.get('content', 'No content')
                            notes_text += f"• _{author} ({timestamp})_: {content[:150]}{'...' if len(content) > 150 else ''}\n"
                        else:
                            # If note is not a dict, just display it as is
                            notes_text += f"• {str(note)[:150]}{'...' if len(str(note)) > 150 else ''}\n"
                elif notes:
                    # Handle any other non-empty value
                    notes_text = f"\n*Notes:*\n{str(notes)[:300]}{'...' if len(str(notes)) > 300 else ''}"
            
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{project_name}*\n{details_text}{notes_text}"
                }
            })
            
            blocks.append({
                "type": "divider"
            })
    
    # Add new projects
    if new_projects:
        blocks.append({
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "🆕 New Projects"
            }
        })
        
        for project in new_projects:
            project_name = project.get('Project Name', 'Unknown Project')
            current_stage = project.get('Current Stage', 'Unknown')
            
            # Get additional project details
            project_link = project.get('Project Name Link', '')
            project_lead = project.get('Project Lead', 'Unknown')
            project_type = project.get('Project Type', 'Unknown')
            start_date = project.get('Start Date', 'Unknown')
            end_date = project.get('End Date', 'Unknown')
            
            # Create project details text
            details_text = (
                f"*Project Details:*\n"
                f"• *Lead:* {project_lead}\n"
                f"• *Type:* {project_type}\n"
                f"• *Timeline:* {start_date} to {end_date}\n"
                f"• *Initial Status:* *{current_stage}*\n"
            )
            
            # Add project link to text if available
            link_text = ""
            if project_link:
                link_text = f"• *Project Link:* <{project_link}|View in Salesforce>\n"
                details_text = details_text.replace("*Project Details:*\n", f"*Project Details:*\n{link_text}")
            
            # Format notes if available
            notes_text = ""
            if project.get('notes'):
                notes = project.get('notes')
                if isinstance(notes, str):
                    # Handle case where notes is a string
                    notes_text = f"\n*Notes:*\n{notes[:300]}{'...' if len(notes) > 300 else ''}"
                elif isinstance(notes, list) and len(notes) > 0:
                    # Handle case where notes is a list of note objects
                    notes_text = "\n\n*Recent Notes:*\n"
                    for note in notes[:3]:  # Only show up to 3 most recent notes
                        if isinstance(note, dict):
                            author = note.get('author', 'Unknown')
                            timestamp = note.get('timestamp', 'Unknown')
                            content = note.get('content', 'No content')
                            notes_text += f"• _{author} ({timestamp})_: {content[:150]}{'...' if len(content) > 150 else ''}\n"
                        else:
                            # If note is not a dict, just display it as is
                            notes_text += f"• {str(note)[:150]}{'...' if len(str(note)) > 150 else ''}\n"
                elif notes:
                    # Handle any other non-empty value
                    notes_text = f"\n*Notes:*\n{str(notes)[:300]}{'...' if len(str(notes)) > 300 else ''}"
            
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{project_name}*\n{details_text}{notes_text}"
                }
            })
        
        blocks.append({
            "type": "divider"
        })
    
    # Add removed projects
    if removed_projects:
        blocks.append({
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "🗑️ Removed Projects"
            }
        })
        
        for project in removed_projects:
            project_name = project.get('Project Name', 'Unknown Project')
            prev_stage = project.get('Previous Stage', 'Unknown')
            
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{project_name}*\nPrevious status: *{prev_stage}*"
                }
            })
    
    return blocks

def send_slack_notification(projects_with_changes):
    """
    Send a notification about project status changes to Slack.
    
    Args:
        projects_with_changes (list): List of projects with status changes
        
    Returns:
        bool: True if notification was sent successfully, False otherwise
    """
    # Initialize Slack
    client, channel_id = initialize_slack()
    if not client or not channel_id:
        logger.error("Failed to initialize Slack configuration")
        return False
    
    # Format message blocks for Slack
    blocks = format_blocks_for_slack(projects_with_changes)
    if not blocks:
        logger.warning("No Slack message blocks to send")
        return False
    
    # Create a summary text version for fallback
    summary_text = f"Status Update: {len(projects_with_changes)} project changes detected."
    
    # Send the notification
    try:
        logger.info(f"Sending notification to Slack channel: {channel_id}")
        
        # Validate blocks are properly formatted for JSON
        import json
        try:
            # Test JSON serialization
            json_string = json.dumps(blocks)
            # Parse it back to ensure it's valid
            blocks = json.loads(json_string)
        except (TypeError, json.JSONDecodeError) as e:
            logger.error(f"JSON serialization failed: {str(e)}")
            # Create a simplified version of blocks as fallback
            blocks = [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "🔄 Project Status Update Report"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Status update with {len(projects_with_changes)} changes detected.*\n\nPlease check the dashboard for details."
                    }
                }
            ]
        
        result = client.chat_postMessage(
            channel=channel_id,
            blocks=blocks,
            text=summary_text  # Fallback text
        )
        
        logger.info(f"Slack notification sent successfully. Message timestamp: {result['ts']}")
        return True
    
    except SlackApiError as e:
        logger.error(f"Error sending Slack notification: {e.response['error']}")
        return False

def save_notification_data(projects_with_changes, output_dir=None):
    """
    Save the notification data to a file for reference.
    
    Args:
        projects_with_changes (list): List of projects with status changes
        output_dir (str, optional): Directory to save the notification data
        
    Returns:
        str: Path to the saved file, or None if save failed
    """
    if not projects_with_changes:
        logger.warning("No notification data to save")
        return None
    
    # Set up output directory
    if output_dir is None:
        output_dir = os.path.join(os.getcwd(), "data", "notifications")
        os.makedirs(output_dir, exist_ok=True)
    
    # Generate output filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"notification_data_{timestamp}.json")
    
    # Save the data
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(projects_with_changes, f, indent=2)
        
        logger.info(f"Notification data saved to: {output_file}")
        return output_file
    
    except Exception as e:
        logger.error(f"Error saving notification data: {str(e)}")
        return None
