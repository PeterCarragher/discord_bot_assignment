import csv
import json
import requests
import time
from typing import List, Dict
import asyncio
import discord

class ChannelSeeder:
    """
    Seeds a Discord channel with messages from CSV files.
    Uses webhooks to post messages with different bot/user personas.
    """
    
    def __init__(self, webhook_url: str):
        """
        Initialize with a webhook URL for the target channel.
        
        To create a webhook:
        1. Go to your Discord channel
        2. Click Settings (gear icon) > Integrations > Webhooks
        3. Click "New Webhook" and copy the webhook URL
        """
        self.webhook_url = webhook_url
        self.bot_avatars = {}  # Map bot names to avatar URLs
        
    def load_edge_list(self, filepath: str) -> List[tuple]:
        """
        Load bot-bot friendship connections from CSV.
        Expected format: bot1_name, bot2_name
        """
        edges = []
        with open(filepath, 'r') as f:
            reader = csv.reader(f)
            next(reader, None)  # Skip header if present
            for row in reader:
                if len(row) >= 2:
                    edges.append((row[0].strip(), row[1].strip()))
        return edges
    
    def load_messages(self, filepath: str) -> List[Dict]:
        """
        Load messages from CSV.
        Expected columns: timestamp, author, content, (optional: avatar_url)
        """
        messages = []
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                messages.append({
                    'timestamp': row.get('timestamp', ''),
                    'author': row['author'].strip(),
                    'content': row['content'],
                    'avatar_url': row.get('avatar_url', None)
                })
        
        # Sort by timestamp if present
        if messages and messages[0]['timestamp']:
            messages.sort(key=lambda x: x['timestamp'])
        
        return messages
    
    def send_webhook_message(self, username: str, content: str, avatar_url: str = None):
        """
        Send a message through the webhook with a custom username and avatar.
        """
        data = {
            "content": content,
            "username": username
        }
        
        if avatar_url:
            data["avatar_url"] = avatar_url
        
        response = requests.post(self.webhook_url, json=data)
        
        # Discord rate limits webhooks to 5 requests per 2 seconds
        if response.status_code == 429:
            retry_after = response.json().get('retry_after', 2)
            print(f"Rate limited. Waiting {retry_after} seconds...")
            time.sleep(retry_after)
            return self.send_webhook_message(username, content, avatar_url)
        
        if response.status_code not in [200, 204]:
            print(f"Error sending message: {response.status_code} - {response.text}")
            return False
        
        return True
    
    def seed_channel(self, messages_file: str, delay: float = 0.5):
        """
        Seed the channel with messages from CSV.
        
        Args:
            messages_file: Path to CSV file with messages
            delay: Delay between messages in seconds (to avoid rate limits)
        """
        messages = self.load_messages(messages_file)
        
        print(f"Seeding channel with {len(messages)} messages...")
        
        for i, msg in enumerate(messages):
            success = self.send_webhook_message(
                username=msg['author'],
                content=msg['content'],
                avatar_url=msg.get('avatar_url')
            )
            
            if success:
                print(f"Sent message {i+1}/{len(messages)}: {msg['author']}: {msg['content'][:50]}...")
            
            time.sleep(delay)  # Respect rate limits
        
        print("Channel seeding complete!")


# Example usage
if __name__ == "__main__":
    # You need to create a webhook in your Discord channel first
    WEBHOOK_URL = "https://discord.com/api/webhooks/1447614305859141786/B9LBy50GeArvGOO30ELcy5TQ1nwrS8fyRTT--QNRjr-oIbfgcuA9HUt7CvPJuW-g0QRf"
    
    seeder = ChannelSeeder(WEBHOOK_URL)
    
    # Load and display edge list (for reference/later use)
    edges = seeder.load_edge_list('data/bot_edges.csv')
    print(f"Loaded {len(edges)} bot-bot connections")
    
    # Seed the channel with messages
    seeder.seed_channel('data/messages.csv', delay=0.6)