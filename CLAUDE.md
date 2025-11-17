# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a CS 152 Discord bot framework for trust and safety engineering. Students implement content moderation features using Python and the discord.py library. The bot monitors messages in group channels and provides a user reporting system.

## Architecture

### Core Components

- `DiscordBot/bot.py`: Main bot client class (`ModBot`) that handles Discord events, message forwarding to mod channels, and routing between channel messages and DMs
- `DiscordBot/report.py`: Report class implementing a state machine for user reporting flow via DMs
- `DiscordBot/tokens.json`: API credentials (gitignored - must be created manually)

### Key Patterns

The bot uses a dual-channel architecture:
- `group-#` channels: Main discussion areas that the bot monitors 
- `group-#-mod` channels: Moderation channels where flagged content appears

The reporting system is implemented as a state machine with states: `REPORT_START`, `AWAITING_MESSAGE`, `MESSAGE_IDENTIFIED`, `REPORT_COMPLETE`.

## Development Commands

### Running the Bot
```bash
cd DiscordBot
python3 bot.py
```

### Installing Dependencies
```bash
python3 -m pip install requests
python3 -m pip install discord.py
```

### Virtual Environment (if needed)
```bash
python3 -m venv venv
source venv/bin/activate
```

## Configuration

### Required Setup
1. Create `DiscordBot/tokens.json` with Discord bot token:
```json
{
    "discord": "your_discord_bot_token_here"
}
```

2. Bot must be named following pattern: "Group # Bot" (where # is group number)

3. Bot requires these Discord permissions: Send Messages, Read Message History, Add Reactions, Embed Links, Attach Files, Read Messages/View Channels

### Bot Behavior
- Forwards all messages from `group-#` channels to corresponding `group-#-mod` channels
- Responds to DMs with `help`, `report`, and `cancel` commands
- Uses message links for reporting flow (Discord message URLs contain guild/channel/message IDs)

## Development Areas

Students typically implement:
- `eval_text()` method in `bot.py` for content evaluation/scoring
- `code_format()` method for displaying evaluation results
- Extended reporting flow in `report.py`
- Additional moderation features and automated actions