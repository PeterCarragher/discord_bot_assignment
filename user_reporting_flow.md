# User Reporting Flow for Hate and Harassment
Your user reporting flow should outline the process that a user is taken through when they attempt to report an instance of your abuse type on your platform. It should do the following:
Offer users the ability to specify the detailed type of abuse
Note steps of the process that require review (automated or manual) 
Clearly identify potential outcomes of a report (nothing, post is removed, shadow block, etc.)


# 1) High-level overview (what the flow must cover)

* The user flow must let the reporter pick a **high-level abuse category** (Spam, Offensive, Harassment, Imminent Danger, etc.).
* After 1–2 prompts the flow must expand in detail for the chosen category; the full detailed downstream logic only needs to be built for the *hate & harassment* branch.
* The moderator flow must accept reports from both **users** and **automated flags** and must provide a triage + action interface, escalation levels, logging, and outcome options.
* Every user action that creates or modifies a report must be paired with an explicit system message confirming what was recorded and showing possible next steps.

---

# 2) Exact user-reporting sequence (step by step)

### Step 0 — Entry points (where a user can start a report)

* Message context menu → **Report**
* Reaction button or `/report <messageID>` command
* Dedicated bot command or a DM to the bot (“report message”)
  **System requirement:** capture the exact *message ID*, *channel ID*, *guild/server ID*, *timestamp*, *message snapshot (text + attachments)* and the *reporter’s user ID* immediately at entry.

---

### Step 1 — Primary prompt: select reason

**System prompt:** `"Please select the reason for reporting this message."`
**UI:** show high-level tiles/buttons:

* Spam
* Offensive content
* Harassment
* Imminent danger / self-harm / threats
* Other

**System actions:**

* Log selected high-level category.
* Attach the original message snapshot (immutable copy) to the report record.

---

### Step 2 — Secondary prompt: sub-type selection

**Requirement:** For every high-level category present a short list of subtypes. Keep the list concise to avoid decision fatigue but specific enough for triage.

Example (Harassment branch must be fully implemented):

* Harassment → options: `Bullying`, `Hate speech directed at me`, `Unwanted sexual content`, `Revealing private information`
* Offensive → `Hate speech`, `Sexually explicit`, `Glorifying violence`, `Copyright violation`
* Spam → `Fraud/Scam`, `Solicitation`, `Impersonation`
* Imminent Danger → `Self-harm/suicidal intent`, `Credible threat of violence`

**System actions:**

* Log subtype choice.
* If user selects *Hate speech* or *Imminent Danger*, show additional context questions (below).

---

### Step 3 — Context & evidence collection (required fields vary by subtype)

**For hate & harassment (mandatory fields)**:

* `Was the content directed at a protected characteristic? (race, religion, gender, sexual orientation, disability, nationality, etc.)` — multi-select.
* `Is the target an individual (e.g., you) or a group?` — radio.
* Optional text box: “Explain what happened” (freeform up to a set limit, e.g., 1000 chars).
* Option to upload additional evidence (files/screenshots). On Discord this can be attachments to the report or webhook to a secure mod channel.

**For imminent danger**:

* `Does the message include a direct threat toward someone?`
* `Did the content indicate a specific plan or location?`
* Option: enable emergency escalation (see escalation rules).

**System actions:**

* Attach user responses to the report record.
* If attachments are provided, store securely and mark as evidence.
* Auto-detect language; flag if non-English (so moderators have language support).

---

### Step 4 — Anti-abuse and rate limits

**UI/system behavior:**

* Limit reporters to N active reports per time window (configurable).
* If a single user files many reports in short order, show: `"We've noticed multiple reports from you. Are you reporting similar messages?"` and offer `Auto-filter similar messages` (optional). This is in your sample flow — implement as an opt-in toggle only visible to the reporting user.
* Provide an “anonymous” option for sensitive reports (report is submitted without exposing the reporter’s identity to the offending user). Note: moderators still get the reporter ID in the backend (for follow-up or abuse detection) unless local policy requires full anonymity.

**System actions:**

* When limits are hit, the system should block new reports and show an explanatory message — do not silently drop them.

---

### Step 5 — Final confirmation & optional mitigation

**System prompt:**

* Standard: `"Thank you for reporting. Our content moderation team will review the message and decide on appropriate action. Possible actions include no action, post removal, account sanctions, and notifying authorities if necessary."`
* Additional optional prompt: `"Would you like to block this user to prevent further messages from them?"` — `Yes` / `No`.

**System actions:**

* Create report record with `status = Submitted` and metadata: reporter, target, message snapshot, category, subtype, evidence.
* If the user chose to block, call Discord API to apply a local user block between reporter and offender (or instruct the user how to block manually if API restrictions apply).

**Data stored:** report ID, timestamps (created_at), reporter ID, target user ID, message ID, channel ID, guild ID, category & subtype, freeform text, evidence attachment IDs, reporter’s IP/metadata if required by policy (careful with privacy laws).

---

# 3) Automated triage rules (system review before manual)

* **Immediate auto-takes**:

  * If `Imminent Danger` with explicit plan/location → mark `Escalate` and flag to higher-priority queue and optionally trigger emergency notification.
  * If media attachment matches known CSAM signatures → immediate quarantine and automated escalation (CSAM policies apply).
* **ML scoring**:

  * Use an automated classifier to score severity for hate speech, targeted harassment, threats. If score > high threshold → auto-quarantine or auto-hide pending manual review. If score between low and high thresholds → queue for standard review.
* **System actions:** For auto-hidden/quarantined messages store the reason and the model score in the report.

---

# 4) Moderator / Manual review flow (step by step)

### Intake/queue

* **Input sources:** user reports, automated flags, moderator reports.
* **Queue fields** displayed for each item:

  * Report ID, priority (auto-scored), category/subtype, reporter (masked if anonymity requested), target user, message snapshot (full), channel/guild, attachments, previous infractions of the target, ML severity score, timestamp of message.
* **Sorting:** moderators can sort by priority, time, or queue type (imminent danger first).

---

### Triage screen (first-tier reviewer)

**Reviewer actions/options (UI buttons):**

1. **No action / Dismiss** — add reason for dismissal (dropdown: insufficient context, not abusive, duplicate, etc.). System logs reviewer ID and comment.
2. **Warn user** — create a templated or custom warning message stored in user record. Optionally attach educational content (behavior guidelines).
3. **Remove content** — delete or hide the offending message (Discord API action) and log action reason.
4. **Temporary restriction** — mute for X days (configurable durations), temporary channel ban, or shadow block (user can post but their posts are invisible to others).
5. **Permanent sanction** — permanent ban or account suspension (requires escalation to second-tier in some orgs).
6. **Escalate** — send to second-tier/special investigations team (for doxxing, organized hate campaigns, repeated serious offenses).
7. **Notify authorities** — for imminent danger or credible threats (system workflow should include the information required for law enforcement: timestamps, copies of messages, evidence attachments, and contact point). This should follow legal/organizational policy — include a checkbox to mark as `law_enforcement_contacted`.
8. **Mark as duplicate** — merge with earlier report(s).

**Reviewer UI must show:**

* Message context (30 messages before/after if available) — to judge intent and context.
* Full history of target user’s prior moderation actions (strike counts, dates, prior warnings).
* Reporter’s prior reporting behavior (to detect serial reporters).
* Quick-apply templates for warnings and bans.

**System actions when reviewer picks action:**

* Update report status (e.g., `Dismissed`, `Content Removed`, `User Warned`, `Temporarily Restricted`, `Escalated`).
* Execute Discord API calls (delete message, ban user, mute, etc.) and record the API result.
* Create audit entry: action taken, reviewer ID, timestamps, rationale (required for non-dismiss outcomes).
* If the action modifies server content, notify the reporter with a templated update (respecting reporter anonymity and legal constraints). Use neutral language — do not reveal private sanctions.

---

### Second-tier / investigations team

**When used:**

* Cases tagged as `Escalate` by first-tier reviewers (doxxing, organized harassment, cross-server brigading, legal risk, high severity hate campaigns).
* Repeated offenses or ambiguous cases needing legal counsel or safety team.

**Second-tier capabilities:**

* Access to cross-server records, IP logs (if allowed), and more robust penalty options (permanent ban across network).
* Ability to coordinate with external law enforcement or safety partners.
* Can authorize escalated sanctions (delete account, remove content network-wide, revoke invite links).

**Notifications:** when second-tier changes a status, the system logs the decision and updates related reports; it may also create remediation tasks (e.g., contact support, prepare legal packet).

---

# 5) Outcomes & what the user sees

* **Possible outcomes** the system must support and log:

  * No action (Dismissed) — with reason.
  * Content removed (message deleted).
  * Warning issued (templated or custom) — stored in offender record.
  * Temporary restrictions — time & scope recorded.
  * Shadow block / visibility restriction.
  * Temporary or permanent ban/suspension.
  * Referral to investigation / law enforcement.
  * Automated mitigation only (e.g., message hidden automatically pending review).
* **Communications to reporter:**

  * Generic status messages: `Report received`, `Under review`, `Action taken: content removed`, `No action taken` (reason optional).
  * Respect privacy: never reveal details about user sanctions beyond what policy allows.

---

# 6) Logging, auditability and appeals

* **Audit log** for every report: report creation, all metadata, classifier scores, moderator actions, timestamps, reviewer IDs, API calls results. Immutable except for appended notes.
* **Appeals process**: Provide a way for the offender to appeal an action. Appeals create a new queue item sent to second-tier review. Log appeals separately and require final reviewer rationale.
* **Retention policy:** Define and implement retention for report data and evidence (e.g., retained for policy/lawful reasons).

---

# 7) Data & fields to record (schema checklist)

* report_id, created_at, last_updated_at
* reporter_user_id (and flag for anonymity preference)
* target_user_id(s)
* message_id, channel_id, guild_id
* message_snapshot: text, attachments (IDs), rendered content (HTML/markdown)
* category, subtype, freeform_explanation
* ml_score, ml_model_version, flags (auto_hidden, quarantined)
* moderation_actions[]: {action_type, reviewer_id, comment, timestamp, duration_if_applicable}
* prior_warning_count_for_target, prior_moderation_history_link
* escalation_status, investigation_team_assigned (if any)
* law_enforcement_contacted flag, contact_timestamp, contact_notes
* appeal_status, appeal_id(s)

---

# 8) Anti-abuse and designer tradeoffs (requirements)

* **Fewer steps vs specificity:** Offer a small number of high-impact subtypes in the first secondary prompt, then ask for details only for those that affect legal/safety outcomes (e.g., imminent danger, hate targeted at protected groups).
* **Spam reporters:** enforce rate limits and require minimal contextual text for repeated reporters.
* **Automatable content:** set clear rules for what can be auto-actioned (e.g., matched CSAM signatures, verified threats, certain explicit images with high confidence). Anything ambiguous or contextual must require human review.
* **Transparency:** report receipts and final notifications must be provided to the reporter (while protecting privacy and legal constraints).
* **Rehabilitation options:** if you want to include rehabilitation (educational warnings, probationary reduced privileges), make these UI actions available to reviewers with templated materials.

---

# 9) Discord implementation notes & constraints (practical)

* Bot must capture `message_id`, `channel_id`, `guild_id` (Discord exposes these in the context menu).
* To snapshot content you can store the message text and attachments at report time (Discord messages can be deleted by user; keep your copy as evidence).
* For blocking users: bots can instruct users how to block or can implement server-level mutes/roles; global user blocks across Discord are not possible from a bot. Use server roles/permissions to implement temporary mutes/restrictions.
* For DM/anonymous reporting: if you accept DM reports to the bot, record reporter ID but offer an option to redact reporter display name when showing to moderators (backend still records ID).
* Ensure the bot follows Discord rate limits and permissions when issuing moderation actions (DELETE MESSAGE, BAN, TIMEOUT (if supported), MANAGE ROLES).

---

# 10) Escalation decision matrix (condensed)

* **Immediate escalate to emergency queue** if: Imminent danger + specific plan/location OR explicit credible threat to person/group.
* **Auto-hide & high priority** if: ML score > threshold OR attachments flagged (CSAM or explicit) OR report contains doxxing.
* **First-tier review** if: medium score or user report with standard harassment/hate speech.
* **Second-tier review** if: repeated offenses, cross-server abuse, legal risk, or request for permanent removal of account.

---

# 11) Minimal UX copy to implement (examples)

* Primary: `"Please select the reason for reporting this message."`
* Confirmation: `"Thank you for reporting. Our content moderation team will review the message and decide on appropriate action. This may include post and/or account removal."`
* Auto-filter opt-in: `"We've noticed you've reported several messages recently. Would you like us to automatically filter out messages similar to the ones you've reported for the next 24 hours? This change will only be visible to you."` (Yes/No)
* Imminent: `"If this message suggests someone is in immediate danger, we may contact local authorities. Do you want us to escalate?"` (Yes/No)

---

# 12) Testing and acceptance criteria (how you know it’s correct)

* Report creates a persisted record with all required fields.
* Reporter can optionally block user as part of the flow.
* Moderators can view all required context and take the listed actions; actions modify Discord state and update the report status.
* Automated triage correctly routes `Imminent Danger` cases to the high-priority queue.
* Rate-limit prevents spam reporting while still enabling a real user to file multiple legitimate reports.
* Audit logs contain uneditable history of decisions and reasons.
* Appeals are possible and routed to second-tier reviewers.
