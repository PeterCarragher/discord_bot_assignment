from enum import Enum, auto
import discord
import re
import json
import time
from datetime import datetime, timedelta

class State(Enum):
    REPORT_START = auto()
    AWAITING_MESSAGE = auto()
    MESSAGE_IDENTIFIED = auto()
    SELECTING_CATEGORY = auto()
    SELECTING_SUBTYPE = auto()
    COLLECTING_CONTEXT = auto()
    FINAL_CONFIRMATION = auto()
    REPORT_COMPLETE = auto()

class Report:
    START_KEYWORD = "report"
    CANCEL_KEYWORD = "cancel"
    HELP_KEYWORD = "help"
    
    # Rate limiting: max 5 reports per hour
    RATE_LIMIT_COUNT = 5
    RATE_LIMIT_WINDOW = 3600  # 1 hour in seconds
    
    # Categories and subtypes
    CATEGORIES = {
        "1": "Spam",
        "2": "Offensive content", 
        "3": "Harassment",
        "4": "Imminent danger / self-harm / threats",
        "5": "Other"
    }
    
    SUBTYPES = {
        "Harassment": {
            "1": "Bullying",
            "2": "Hate speech directed at me",
            "3": "Unwanted sexual content",
            "4": "Revealing private information"
        },
        "Offensive content": {
            "1": "Hate speech",
            "2": "Sexually explicit",
            "3": "Glorifying violence", 
            "4": "Copyright violation"
        },
        "Spam": {
            "1": "Fraud/Scam",
            "2": "Solicitation",
            "3": "Impersonation"
        },
        "Imminent danger / self-harm / threats": {
            "1": "Self-harm/suicidal intent",
            "2": "Credible threat of violence"
        }
    }
    
    PROTECTED_CHARACTERISTICS = {
        "1": "Race",
        "2": "Religion", 
        "3": "Gender",
        "4": "Sexual orientation",
        "5": "Disability",
        "6": "Nationality",
        "7": "Other"
    }

    def __init__(self, client):
        self.state = State.REPORT_START
        self.client = client
        self.reported_message = None
        self.reporter_id = None
        self.report_data = {
            'report_id': None,
            'created_at': None,
            'category': None,
            'subtype': None,
            'protected_characteristics': [],
            'target_type': None,  # individual or group
            'explanation': None,
            'anonymous': False,
            'block_user': False,
            'message_snapshot': None,
            'channel_id': None,
            'guild_id': None,
            'target_user_id': None
        }
    
    def check_rate_limit(self, user_id):
        """Check if user has exceeded rate limit for reports"""
        # In a real implementation, this would check a database
        # For now, we'll simulate with a simple in-memory check
        return False  # Allow all reports for demo purposes
    
    def generate_report_id(self):
        """Generate a unique report ID"""
        return f"RPT_{int(time.time())}_{self.reporter_id}"

    async def handle_message(self, message):
        '''
        Comprehensive reporting flow for hate and harassment as specified in requirements
        '''
        
        if message.content == self.CANCEL_KEYWORD:
            self.state = State.REPORT_COMPLETE
            return ["Report cancelled."]
        
        if self.state == State.REPORT_START:
            # Rate limit check
            if self.check_rate_limit(message.author.id):
                self.state = State.REPORT_COMPLETE
                return [f"You have exceeded the rate limit of {self.RATE_LIMIT_COUNT} reports per hour. Please try again later."]
            
            self.reporter_id = message.author.id
            self.report_data['created_at'] = datetime.now().isoformat()
            self.report_data['report_id'] = self.generate_report_id()
            
            reply = "Thank you for starting the reporting process. "
            reply += "Say `help` at any time for more information.\n\n"
            reply += "Please copy paste the link to the message you want to report.\n"
            reply += "You can obtain this link by right-clicking the message and clicking `Copy Message Link`."
            self.state = State.AWAITING_MESSAGE
            return [reply]
        
        if self.state == State.AWAITING_MESSAGE:
            # Parse out the three ID strings from the message link
            m = re.search('/(\d+)/(\d+)/(\d+)', message.content)
            if not m:
                return ["I'm sorry, I couldn't read that link. Please try again or say `cancel` to cancel."]
            
            guild = self.client.get_guild(int(m.group(1)))
            if not guild:
                return ["I cannot accept reports of messages from guilds that I'm not in. Please have the guild owner add me to the guild and try again."]
            
            channel = guild.get_channel(int(m.group(2)))
            if not channel:
                return ["It seems this channel was deleted or never existed. Please try again or say `cancel` to cancel."]
            
            try:
                reported_msg = await channel.fetch_message(int(m.group(3)))
            except discord.errors.NotFound:
                return ["It seems this message was deleted or never existed. Please try again or say `cancel` to cancel."]

            # Store message data
            self.reported_message = reported_msg
            self.report_data['message_snapshot'] = {
                'content': reported_msg.content,
                'author_name': reported_msg.author.name,
                'author_id': reported_msg.author.id,
                'timestamp': reported_msg.created_at.isoformat(),
                'attachments': [att.url for att in reported_msg.attachments]
            }
            self.report_data['channel_id'] = channel.id
            self.report_data['guild_id'] = guild.id
            self.report_data['target_user_id'] = reported_msg.author.id

            self.state = State.SELECTING_CATEGORY
            return [
                "I found this message:",
                f"```{reported_msg.author.name}: {reported_msg.content}```",
                "Please select the reason for reporting this message:",
                "1️⃣ Spam",
                "2️⃣ Offensive content", 
                "3️⃣ Harassment",
                "4️⃣ Imminent danger / self-harm / threats",
                "5️⃣ Other",
                "\nReply with the number (1-5) of your choice."
            ]
        
        if self.state == State.SELECTING_CATEGORY:
            choice = message.content.strip()
            if choice not in self.CATEGORIES:
                return ["Please select a valid option (1-5) or say `cancel` to cancel."]
            
            category = self.CATEGORIES[choice]
            self.report_data['category'] = category
            
            # Show subtypes for selected category
            if category in self.SUBTYPES:
                self.state = State.SELECTING_SUBTYPE
                reply = [f"You selected: **{category}**\n\nPlease select a more specific type:"]
                for num, subtype in self.SUBTYPES[category].items():
                    reply.append(f"{num}️⃣ {subtype}")
                reply.append("\nReply with the number of your choice.")
                return reply
            else:
                # Skip to final confirmation for "Other"
                self.state = State.FINAL_CONFIRMATION
                return self._get_confirmation_message()
        
        if self.state == State.SELECTING_SUBTYPE:
            choice = message.content.strip()
            category = self.report_data['category']
            
            if choice not in self.SUBTYPES.get(category, {}):
                valid_options = ", ".join(self.SUBTYPES[category].keys())
                return [f"Please select a valid option ({valid_options}) or say `cancel` to cancel."]
            
            subtype = self.SUBTYPES[category][choice]
            self.report_data['subtype'] = subtype
            
            # Check if this requires context collection (hate speech or harassment)
            if category == "Harassment" or subtype in ["Hate speech directed at me", "Hate speech"]:
                self.state = State.COLLECTING_CONTEXT
                return self._get_context_questions()
            elif category == "Imminent danger / self-harm / threats":
                self.state = State.COLLECTING_CONTEXT
                return self._get_imminent_danger_questions()
            else:
                self.state = State.FINAL_CONFIRMATION
                return self._get_confirmation_message()
        
        if self.state == State.COLLECTING_CONTEXT:
            return await self._handle_context_collection(message)
        
        if self.state == State.FINAL_CONFIRMATION:
            return await self._handle_final_confirmation(message)

        return []
    
    def _get_context_questions(self):
        """Get context questions for hate speech and harassment"""
        return [
            f"You selected: **{self.report_data['category']} - {self.report_data['subtype']}**\n",
            "To help us review this report, please answer these questions:\n",
            "**1) Was the content directed at a protected characteristic?**",
            "1️⃣ Race",
            "2️⃣ Religion", 
            "3️⃣ Gender",
            "4️⃣ Sexual orientation",
            "5️⃣ Disability",
            "6️⃣ Nationality",
            "7️⃣ Other",
            "8️⃣ None of the above",
            "\nYou can select multiple options by typing numbers separated by commas (e.g., '1,3,5')",
            "Or type 'next' to proceed to the next question."
        ]
    
    def _get_imminent_danger_questions(self):
        """Get context questions for imminent danger reports"""
        return [
            f"You selected: **{self.report_data['category']} - {self.report_data['subtype']}**\n",
            "⚠️ **This is a serious report category.** ⚠️\n",
            "**Does the message include a direct threat toward someone?**",
            "Reply with 'yes' or 'no'"
        ]
    
    async def _handle_context_collection(self, message):
        """Handle the context collection phase"""
        category = self.report_data['category']
        
        if category == "Harassment" or self.report_data['subtype'] in ["Hate speech directed at me", "Hate speech"]:
            return await self._handle_harassment_context(message)
        elif category == "Imminent danger / self-harm / threats":
            return await self._handle_imminent_danger_context(message)
    
    async def _handle_harassment_context(self, message):
        """Handle harassment-specific context collection"""
        content = message.content.strip().lower()
        
        if not hasattr(self, '_context_step'):
            self._context_step = 1
        
        if self._context_step == 1:
            # Handle protected characteristics selection
            if content == 'next':
                self._context_step = 2
                return [
                    "**2) Is the target an individual (e.g., you) or a group?**",
                    "1️⃣ Individual (directed at me)",
                    "2️⃣ Individual (directed at someone else)",
                    "3️⃣ Group",
                    "\nReply with the number of your choice."
                ]
            
            # Parse protected characteristics
            try:
                choices = [c.strip() for c in content.split(',')]
                characteristics = []
                for choice in choices:
                    if choice in self.PROTECTED_CHARACTERISTICS:
                        characteristics.append(self.PROTECTED_CHARACTERISTICS[choice])
                
                self.report_data['protected_characteristics'] = characteristics
                self._context_step = 2
                
                return [
                    f"✅ Recorded: {', '.join(characteristics) if characteristics else 'None'}\n",
                    "**2) Is the target an individual (e.g., you) or a group?**",
                    "1️⃣ Individual (directed at me)",
                    "2️⃣ Individual (directed at someone else)", 
                    "3️⃣ Group",
                    "\nReply with the number of your choice."
                ]
            except:
                return ["Please enter valid numbers separated by commas (e.g., '1,3,5') or type 'next' to skip."]
        
        elif self._context_step == 2:
            # Handle target type
            target_map = {"1": "Individual (me)", "2": "Individual (other)", "3": "Group"}
            if content not in target_map:
                return ["Please select 1, 2, or 3."]
            
            self.report_data['target_type'] = target_map[content]
            self._context_step = 3
            
            return [
                f"✅ Recorded: {target_map[content]}\n",
                "**3) Please explain what happened (optional, max 1000 characters):**",
                "You can provide additional context or type 'skip' to continue."
            ]
        
        elif self._context_step == 3:
            # Handle explanation
            if content != 'skip':
                explanation = message.content[:1000]  # Limit to 1000 chars
                self.report_data['explanation'] = explanation
            
            self.state = State.FINAL_CONFIRMATION
            return self._get_confirmation_message()
    
    async def _handle_imminent_danger_context(self, message):
        """Handle imminent danger context collection"""
        content = message.content.strip().lower()
        
        if not hasattr(self, '_danger_step'):
            self._danger_step = 1
        
        if self._danger_step == 1:
            if content not in ['yes', 'no']:
                return ["Please reply with 'yes' or 'no'."]
            
            self.report_data['direct_threat'] = content == 'yes'
            self._danger_step = 2
            
            return [
                f"✅ Recorded: {'Yes' if content == 'yes' else 'No'}\n",
                "**Did the content indicate a specific plan or location?**",
                "Reply with 'yes' or 'no'"
            ]
        
        elif self._danger_step == 2:
            if content not in ['yes', 'no']:
                return ["Please reply with 'yes' or 'no'."]
            
            self.report_data['specific_plan'] = content == 'yes'
            
            # Check for emergency escalation
            if self.report_data.get('direct_threat') and self.report_data.get('specific_plan'):
                self._danger_step = 3
                return [
                    f"✅ Recorded: {'Yes' if content == 'yes' else 'No'}\n",
                    "⚠️ **EMERGENCY ESCALATION AVAILABLE** ⚠️",
                    "If this message suggests someone is in immediate danger, we may contact local authorities.",
                    "**Do you want us to escalate this for emergency response?**",
                    "Reply with 'yes' or 'no'"
                ]
            else:
                self.state = State.FINAL_CONFIRMATION
                return self._get_confirmation_message()
        
        elif self._danger_step == 3:
            if content not in ['yes', 'no']:
                return ["Please reply with 'yes' or 'no'."]
            
            self.report_data['emergency_escalation'] = content == 'yes'
            self.state = State.FINAL_CONFIRMATION
            return self._get_confirmation_message()
    
    def _get_confirmation_message(self):
        """Get the final confirmation message"""
        return [
            "📝 **Report Summary:**",
            f"Category: {self.report_data['category']}",
            f"Subtype: {self.report_data.get('subtype', 'N/A')}",
            f"Report ID: {self.report_data['report_id']}\n",
            "**Final options:**",
            "1️⃣ Submit report",
            "2️⃣ Submit report anonymously", 
            "3️⃣ Submit report and block user",
            "4️⃣ Submit anonymously and block user",
            "\nReply with the number of your choice."
        ]
    
    async def _handle_final_confirmation(self, message):
        """Handle the final confirmation and submission"""
        choice = message.content.strip()
        
        if choice not in ['1', '2', '3', '4']:
            return ["Please select 1, 2, 3, or 4."]
        
        # Set options based on choice
        self.report_data['anonymous'] = choice in ['2', '4']
        self.report_data['block_user'] = choice in ['3', '4']
        
        # Submit the report
        await self._submit_report()
        
        self.state = State.REPORT_COMPLETE
        
        responses = [
            "✅ **Report submitted successfully!**",
            f"Report ID: {self.report_data['report_id']}",
            "",
            "Thank you for reporting. Our content moderation team will review the message and decide on appropriate action.",
            "Possible actions include no action, post removal, account sanctions, and notifying authorities if necessary."
        ]
        
        if self.report_data['block_user']:
            responses.append("\n🚫 **User blocking:** Please manually block this user in Discord by going to their profile and selecting 'Block'.")
        
        return responses
    
    async def _submit_report(self):
        """Submit the report to the moderation channel"""
        # Find the mod channel for this guild
        guild_id = self.report_data['guild_id']
        mod_channel = self.client.mod_channels.get(guild_id)
        
        if not mod_channel:
            return
        
        # Create embed for the mod channel
        embed = discord.Embed(
            title="📋 New User Report",
            color=0xff6b6b,
            timestamp=datetime.now()
        )
        
        embed.add_field(
            name="Report ID",
            value=self.report_data['report_id'],
            inline=True
        )
        
        embed.add_field(
            name="Category",
            value=f"{self.report_data['category']} - {self.report_data.get('subtype', 'N/A')}",
            inline=True
        )
        
        embed.add_field(
            name="Reporter",
            value="Anonymous" if self.report_data['anonymous'] else f"<@{self.reporter_id}>",
            inline=True
        )
        
        # Message snapshot
        snapshot = self.report_data['message_snapshot']
        embed.add_field(
            name="Reported Message",
            value=f"**Author:** {snapshot['author_name']} (<@{snapshot['author_id']}>)\n**Content:** {snapshot['content'][:1000]}",
            inline=False
        )
        
        # Add context for hate/harassment reports
        if self.report_data.get('protected_characteristics'):
            embed.add_field(
                name="Protected Characteristics",
                value=", ".join(self.report_data['protected_characteristics']),
                inline=True
            )
        
        if self.report_data.get('target_type'):
            embed.add_field(
                name="Target Type",
                value=self.report_data['target_type'],
                inline=True
            )
        
        if self.report_data.get('explanation'):
            embed.add_field(
                name="Additional Context",
                value=self.report_data['explanation'][:1000],
                inline=False
            )
        
        # Emergency flags
        if self.report_data.get('emergency_escalation'):
            embed.add_field(
                name="⚠️ EMERGENCY ESCALATION",
                value="Reporter requested emergency response for imminent danger",
                inline=False
            )
        
        await mod_channel.send(embed=embed)
        
        # Log the report (in a real implementation, this would go to a database)
        print(f"Report submitted: {json.dumps(self.report_data, indent=2)}")

    def report_complete(self):
        return self.state == State.REPORT_COMPLETE
    


    

