import os
import time
from datetime import datetime
import pytz
from dotenv import load_dotenv
from pushover_complete import PushoverAPI
from test_updated import main as check_visa

# Load environment variables
load_dotenv()

def send_notification(title, message):
    """Send notification via Pushover"""
    try:
        token = os.getenv('PUSHOVER_TOKEN')
        user = os.getenv('PUSHOVER_USER')
        
        if not token or not user:
            print(f"ERROR: Missing Pushover credentials. Token: {'set' if token else 'MISSING'}, User: {'set' if user else 'MISSING'}")
            return False
        
        print(f"Attempting to send notification: {title}")
        
        # Initialize Pushover with both token and user key
        client = PushoverAPI(token)
        
        # Send notification with cosmic sound
        response = client.send_message(
            user,
            message,
            title=title,
            sound='cosmic'
        )
        
        # Response can be either a dict or response object
        if isinstance(response, dict):
            # It's a dict response
            if response.get('status') == 1:
                print(f"Notification sent successfully: {title}")
                return True
            else:
                print(f"Failed to send notification. Response: {response}")
                return False
        else:
            # It's a response object
            if response.ok:
                print(f"Notification sent successfully: {title}")
                return True
            else:
                print(f"Failed to send notification. Status: {response.status_code}")
                print(f"Response: {response.text if hasattr(response, 'text') else 'No response text'}")
                return False
    except Exception as e:
        print(f"Error sending notification: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def get_latest_status():
    """Get the latest status from the visa_status.txt file"""
    try:
        with open('visa_status.txt', 'r', encoding='utf-8') as f:
            content = f.read()
            # Extract the first (latest) status
            status_section = content.split('==================================================')[0]
            
            # Extract date, title and description
            lines = status_section.strip().split('\n')
            date_line = next(line for line in lines if line.strip().startswith('Date:'))
            title_line = next(line for line in lines if line.strip().startswith('Title:'))
            desc_line = next(line for line in lines if line.strip().startswith('Description:'))
            
            date = date_line.split('Date:')[1].strip()
            title = title_line.split('Title:')[1].strip()
            description = desc_line.split('Description:')[1].strip()
            
            return {
                'date': date,
                'title': title,
                'description': description
            }
    except Exception as e:
        print(f"Error reading status file: {e}")
        return None

def is_status_changed(status):
    """Check if status has changed from default"""
    if status is None:
        return False
    return (status['title'] != "EN TRAMITACIÓN" or 
            status['description'] != "Pendiente de resolución")

def should_send_daily_update():
    """Check if we should send daily update (6pm to 7pm on weekdays)"""
    # CONFIGURE YOUR TIMEZONE - Examples:
    # 'Africa/Tunis', 'Europe/Madrid', 'America/New_York', 'Asia/Tokyo'
    # Full list: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones
    now = datetime.now(pytz.timezone('Africa/Tunis'))
    
    # Check if it's a weekday (0 = Monday, 6 = Sunday)
    if now.weekday() >= 5:  # Saturday or Sunday
        return False
        
    # Check if it's between 6pm (18:00) and 7pm (19:00)
    return now.hour == 18  # Between 18:00 and 18:59

def main():
    # CONFIGURE YOUR TIMEZONE HERE
    timezone = 'Africa/Tunis'  # Change to your timezone
    print(f"Starting visa status check at {datetime.now(pytz.timezone(timezone))}")
    
    # Run the visa status check
    check_visa()
    
    # Get the latest status
    status = get_latest_status()
    if status is None:
        print("Could not get latest status")
        return
    
    print(f"Current status: {status['title']} - {status['description']}")
    
    # Check for status change
    status_changed = is_status_changed(status)
    print(f"Status changed: {status_changed}")
    
    if status_changed:
        print("Sending status change notification...")
        send_notification(
            "🚨 Visa Status Change Alert!",
            f"Status has changed!\n\nNew Status: {status['title']}\nDescription: {status['description']}\nDate: {status['date']}"
        )
    
    # Check for daily update time (6pm-7pm on weekdays)
    should_send = should_send_daily_update()
    print(f"Should send daily update (6pm-7pm): {should_send}")
    
    if should_send:
        print("Sending daily evening update...")
        send_notification(
            "📅 Daily Visa Status Update",
            f"Current Status: {status['title']}\nDescription: {status['description']}\nLast Updated: {status['date']}"
        )
    
    print("Visa status check completed at", datetime.now(pytz.timezone(timezone)).strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()