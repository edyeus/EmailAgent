# Product Requirements Document: AI Email Agent

**Version:** 1.0
**Last Updated:** 2026-02-07
**Status:** Final
**Document Owner:** Product Team

---

## 1. Overview

The AI Email Agent is a privacy-first, Python-based email management tool that runs continuously on a user's local machine to automatically triage incoming Gmail messages. It leverages a local large language model (Mistral 7B via Ollama) to intelligently classify emails, flag actionable items, draft contextual replies, and send timely desktop notifications—all without sending email content to external services.

### Problem Statement

Users receiving high volumes of email (200+ messages per day) struggle to:
- Quickly identify which emails require immediate attention or action
- Distinguish genuinely important messages from promotional noise
- Maintain inbox zero without spending hours manually reviewing messages
- Respond promptly to time-sensitive requests (approvals, meeting invites, deadlines)
- Draft thoughtful replies efficiently

Existing solutions either:
- Send sensitive email data to cloud-based AI services (privacy concern)
- Lack intelligent context-aware classification beyond simple keyword filtering
- Require manual rule creation and maintenance
- Don't support automated reply drafting

---

## 2. Goals and Success Metrics

### Primary Goals
1. **Reduce email triage time** by automatically identifying actionable emails
2. **Preserve user privacy** by processing all email content locally
3. **Accelerate response time** by drafting contextual replies for common requests
4. **Surface urgent items** through timely desktop notifications
5. **Minimize false positives** to maintain user trust in the classification system

### Success Metrics
- **Time saved:** Reduce daily email processing time by 50% (baseline: 60 minutes/day)
- **Classification accuracy:** Achieve 85%+ precision on actionable email detection within 2 weeks of use
- **Notification relevance:** Maintain <10% notification dismissal rate without action
- **User satisfaction:** User reports increased confidence that no important email is missed
- **Performance:** Process 200 emails in <30 minutes on mid-tier hardware

### Non-Goals
- **Not** building an enterprise/multi-user system
- **Not** supporting email providers beyond Gmail (v1.0)
- **Not** using cloud-based AI models or sending email content to external APIs
- **Not** automating sending of replies without user review (safety measure)
- **Not** modifying or deleting emails automatically
- **Not** providing a graphical user interface (CLI/daemon only in v1.0)

---

## 3. Target User

**Primary Persona: Alex, the Busy Professional**

- **Role:** Knowledge worker, consultant, or small business owner
- **Email volume:** 150–300 emails per day
- **Pain points:**
  - Drowning in promotional emails despite Gmail filters
  - Missing time-sensitive requests buried in inbox
  - Spending 1–2 hours daily on email management
  - Context-switching fatigue from constant email checking
- **Technical comfort:** Comfortable running Python scripts and command-line tools
- **Privacy sensitivity:** High—prefers not to send work/personal email to third-party AI services
- **Environment:** Uses Gmail as primary email; works on macOS, Linux, or Windows desktop

---

## 4. User Stories

### Epic: Email Monitoring and Classification

**US-001: Continuous Monitoring**
As a busy professional, I want the agent to continuously monitor my Gmail inbox so that I don't have to manually check for new emails every few minutes.

**Acceptance Criteria:**
- Given the daemon is running, when a new unread email arrives, then it is detected within the configured poll interval
- Given no new emails arrive, when the poll interval elapses, then the agent checks Gmail without consuming excessive API quota
- Given a network error occurs, when the agent attempts to fetch emails, then it retries gracefully without crashing

---

**US-002: Pre-Filter Low-Value Email**
As a user receiving promotional and social emails, I want the agent to skip Gmail's Promotions, Social, Updates, and Forums categories so that the AI only analyzes emails likely to be actionable.

**Acceptance Criteria:**
- Given an unread email is in the Promotions category, when the agent fetches emails, then it is excluded from AI analysis
- Given an unread email is in Social, Updates, or Forums, when the agent fetches emails, then it is excluded from AI analysis
- Given an unread email is in the Primary inbox, when the agent fetches emails, then it proceeds to AI classification
- Given Gmail category detection fails, when the agent encounters the email, then it defaults to processing the email (fail-safe)

---

**US-003: AI-Powered Classification**
As a user, I want the agent to classify each email into actionable categories using local AI so that I can quickly understand what requires my attention without compromising privacy.

**Acceptance Criteria:**
- Given an email contains a direct question to me, when analyzed, then it is classified as "Needs Reply"
- Given an email contains invoice/billing language, when analyzed, then it is classified as "Bill to Pay"
- Given an email contains a meeting invitation or scheduling request, when analyzed, then it is classified as "Meeting Request"
- Given an email assigns a task or mentions a deadline, when analyzed, then it is classified as "Deadline/Task Assigned"
- Given an email requests approval or sign-off, when analyzed, then it is classified as "Approval Needed"
- Given an email is informational only, when analyzed, then it is classified as "Not Actionable"
- Given the AI model is unavailable, when analysis is attempted, then the agent logs an error and skips that email without crashing

---

**US-004: Star Actionable Emails**
As a user, I want actionable emails to be starred in Gmail so that I can easily find them later using Gmail's starred view.

**Acceptance Criteria:**
- Given an email is classified as actionable (categories: Needs Reply, Bill to Pay, Meeting Request, Deadline/Task Assigned, Approval Needed), when classification completes, then the email is starred via Gmail API
- Given an email is classified as "Not Actionable", when classification completes, then it is not starred
- Given an email is already starred, when the agent attempts to star it, then the operation is idempotent (no error)

---

**US-005: Draft Contextual Replies**
As a user, I want the agent to draft friendly replies for emails needing a response so that I can save time composing from scratch.

**Acceptance Criteria:**
- Given an email is classified as "Needs Reply", when classification completes, then a draft reply is generated using Mistral 7B
- Given a reply is drafted, when I open Gmail, then the draft appears in my Drafts folder with appropriate threading
- Given the reply tone, when drafts are generated, then they use casual and friendly language
- Given an email does not need a reply, when classification completes, then no draft is created
- Given reply generation fails, when the agent encounters an error, then it logs the failure and continues processing other emails

---

**US-006: Desktop Notifications**
As a user, I want to receive desktop notifications for high-priority actionable emails so that I can respond promptly without constantly monitoring my inbox.

**Acceptance Criteria:**
- Given an email is classified as high-priority (Approval Needed, Deadline/Task Assigned, Meeting Request, Bill to Pay), when classification completes, then a desktop notification is sent
- Given an email is classified as "Needs Reply" (lower urgency), when classification completes, then a notification is optional (configurable)
- Given a notification is sent, when I click it, then my default email client opens to that email thread
- Given multiple high-priority emails arrive simultaneously, when notifications are sent, then they do not spam the user (batch or rate-limit)

---

### Epic: Configuration and Control

**US-007: Configurable Poll Interval**
As a user, I want to configure how often the agent checks for new emails so that I can balance responsiveness with system resource usage.

**Acceptance Criteria:**
- Given a configuration file exists, when the agent starts, then it reads the poll interval value
- Given the poll interval is set to 60 seconds, when the agent runs, then it checks Gmail approximately every 60 seconds
- Given an invalid poll interval is configured, when the agent starts, then it defaults to 120 seconds and logs a warning

---

**US-008: Configurable AI Model**
As a user, I want to configure which Ollama model to use so that I can choose between speed, accuracy, and resource consumption.

**Acceptance Criteria:**
- Given a configuration file specifies "mistral:7b", when the agent starts, then it uses that model
- Given a configuration file specifies a different model (e.g., "llama3:8b"), when the agent starts, then it uses that model
- Given the specified model is not available in Ollama, when the agent starts, then it logs an error and exits gracefully

---

**US-009: Graceful Daemon Control**
As a user, I want to start, stop, and restart the daemon reliably so that I can control when email monitoring is active.

**Acceptance Criteria:**
- Given the daemon is not running, when I execute the start command, then the daemon starts and begins monitoring
- Given the daemon is running, when I send a stop signal (SIGTERM/SIGINT), then it completes the current processing cycle and exits cleanly
- Given the daemon crashes, when I check logs, then I can diagnose the failure reason
- Given the daemon is running, when the system restarts, then the daemon does not auto-start (user must manually enable this behavior)

---

## 5. Functional Requirements

### 5.1 Email Fetching (FR-001)

**Description:** The agent must continuously fetch unread emails from the user's Gmail account via the Gmail API.

**Requirements:**
- **FR-001.1:** Authenticate using OAuth 2.0 with offline access to Gmail API
- **FR-001.2:** Store OAuth tokens securely in a local credentials file with restricted file permissions (600)
- **FR-001.3:** Fetch only unread emails on each poll cycle
- **FR-001.4:** Mark emails as processed internally (e.g., via metadata or local tracking) to avoid re-processing
- **FR-001.5:** Respect Gmail API rate limits (default: 250 quota units/user/second)
- **FR-001.6:** Implement exponential backoff on API errors (429, 500, 503)
- **FR-001.7:** Poll interval must be configurable (default: 120 seconds)

---

### 5.2 Pre-Filtering (FR-002)

**Description:** Before AI analysis, filter out emails from Gmail categories that are rarely actionable.

**Requirements:**
- **FR-002.1:** Exclude emails in the following Gmail system categories:
  - `CATEGORY_PROMOTIONS`
  - `CATEGORY_SOCIAL`
  - `CATEGORY_UPDATES`
  - `CATEGORY_FORUMS`
- **FR-002.2:** Process emails in `CATEGORY_PRIMARY` and uncategorized emails
- **FR-002.3:** Log the count of pre-filtered emails for user visibility
- **FR-002.4:** If category labels are unavailable (edge case), default to processing the email

---

### 5.3 AI Classification (FR-003)

**Description:** Use a local Ollama-hosted LLM to classify each email into actionable categories.

**Requirements:**
- **FR-003.1:** Send email subject, sender, and body text to Mistral 7B (or configured model) via Ollama API
- **FR-003.2:** Use a structured prompt that returns one of the following classifications:
  - **Needs Reply:** Email contains a question or request directed at the user
  - **Bill to Pay:** Email contains an invoice, payment reminder, or billing notice
  - **Meeting Request:** Email proposes a meeting, calendar invite, or scheduling discussion
  - **Deadline/Task Assigned:** Email assigns a task or mentions a due date/deadline
  - **Approval Needed:** Email requests user approval, sign-off, or decision
  - **Not Actionable:** Email is informational, FYI, or otherwise does not require user action
- **FR-003.3:** Handle ambiguous cases by defaulting to the most conservative actionable category
- **FR-003.4:** Include a confidence score in the LLM response (optional for v1.0, recommended for future)
- **FR-003.5:** Timeout LLM requests after 30 seconds to prevent blocking
- **FR-003.6:** Log classification results (category + email ID) for debugging and audit

---

### 5.4 Email Starring (FR-004)

**Description:** Automatically star emails in Gmail that are classified as actionable.

**Requirements:**
- **FR-004.1:** Apply the `STARRED` label to emails in the following categories:
  - Needs Reply
  - Bill to Pay
  - Meeting Request
  - Deadline/Task Assigned
  - Approval Needed
- **FR-004.2:** Do not star emails classified as "Not Actionable"
- **FR-004.3:** Use Gmail API `modify` endpoint to add the star
- **FR-004.4:** Operation must be idempotent (starring an already-starred email does not error)
- **FR-004.5:** Log starring actions for user audit trail

---

### 5.5 Reply Drafting (FR-005)

**Description:** Automatically generate draft replies for emails requiring a response.

**Requirements:**
- **FR-005.1:** Generate draft replies only for emails classified as "Needs Reply"
- **FR-005.2:** Use the same Ollama LLM (Mistral 7B or configured model) to generate the draft
- **FR-005.3:** Draft tone must be casual and friendly (not formal or robotic)
- **FR-005.4:** Include context from the original email in the draft generation prompt
- **FR-005.5:** Insert the draft into Gmail Drafts via Gmail API in the same thread as the original email
- **FR-005.6:** Prepend a disclaimer to drafts: `[Auto-drafted by AI Email Agent - please review before sending]`
- **FR-005.7:** Do not automatically send drafts (user must manually review and send)
- **FR-005.8:** Log draft creation (email ID + draft ID) for debugging
- **FR-005.9:** If draft creation fails, log error but continue processing other emails

---

### 5.6 Desktop Notifications (FR-006)

**Description:** Send native desktop notifications for high-priority actionable emails.

**Requirements:**
- **FR-006.1:** Trigger notifications for emails classified as:
  - Approval Needed (always)
  - Deadline/Task Assigned (always)
  - Meeting Request (always)
  - Bill to Pay (always)
  - Needs Reply (configurable, default: off)
- **FR-006.2:** Notification must include:
  - Email subject (truncated to 60 characters if necessary)
  - Sender name/email
  - Classification category
- **FR-006.3:** Clicking the notification should open the email in the user's default browser (Gmail web interface)
- **FR-006.4:** Use cross-platform notification library (e.g., `plyer` or `notify-py`) to support macOS, Linux, Windows
- **FR-006.5:** Rate-limit notifications to max 5 per minute to avoid spam
- **FR-006.6:** If multiple high-priority emails arrive simultaneously, batch into a single summary notification (optional for v1.0)
- **FR-006.7:** Notifications must respect OS-level "Do Not Disturb" settings (handled by OS, not agent)

---

### 5.7 Daemon Architecture (FR-007)

**Description:** The agent runs as a long-lived background process (daemon).

**Requirements:**
- **FR-007.1:** Run continuously until stopped by user signal (SIGTERM, SIGINT) or system shutdown
- **FR-007.2:** Implement a main event loop that:
  1. Fetches unread emails
  2. Pre-filters by category
  3. Classifies remaining emails
  4. Stars actionable emails
  5. Drafts replies where needed
  6. Sends notifications
  7. Waits for poll interval
  8. Repeats
- **FR-007.3:** Gracefully handle interruption (Ctrl+C) by completing current processing before exit
- **FR-007.4:** Log daemon start, stop, and crash events
- **FR-007.5:** Maintain a PID file (e.g., `/tmp/email_agent.pid`) to prevent multiple instances
- **FR-007.6:** Provide a health check mechanism (e.g., log heartbeat every 10 minutes)

---

### 5.8 Configuration Management (FR-008)

**Description:** All user-configurable settings must be managed via a configuration file.

**Requirements:**
- **FR-008.1:** Use a YAML or JSON configuration file (e.g., `config.yaml`)
- **FR-008.2:** Configuration file location: `~/.emailagent/config.yaml` (default)
- **FR-008.3:** Allow override via `--config` CLI argument
- **FR-008.4:** Configurable parameters:
  - `poll_interval_seconds` (default: 120)
  - `ollama_model` (default: "mistral:7b")
  - `ollama_api_url` (default: "http://localhost:11434")
  - `notify_on_needs_reply` (default: false)
  - `gmail_credentials_path` (default: "~/.emailagent/credentials.json")
  - `gmail_token_path` (default: "~/.emailagent/token.json")
  - `log_level` (default: "INFO")
  - `log_file_path` (default: "~/.emailagent/agent.log")
- **FR-008.5:** Validate configuration on startup and fail fast with clear error messages if invalid
- **FR-008.6:** Support environment variable overrides (e.g., `EMAIL_AGENT_POLL_INTERVAL`)

---

### 5.9 Logging and Observability (FR-009)

**Description:** Comprehensive logging to support debugging and user transparency.

**Requirements:**
- **FR-009.1:** Log to file (default: `~/.emailagent/agent.log`)
- **FR-009.2:** Support log levels: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **FR-009.3:** Log rotation: Max 10MB per file, keep last 5 files
- **FR-009.4:** Log entries must include timestamp, log level, and message
- **FR-009.5:** Log the following events:
  - Daemon start/stop
  - OAuth token refresh
  - Email fetch count per cycle
  - Pre-filter counts by category
  - Classification results (email ID, category)
  - Starring actions
  - Draft creation
  - Notification sends
  - API errors and retries
  - LLM timeouts or failures
- **FR-009.6:** Redact sensitive information (email body content, tokens) from logs
- **FR-009.7:** Provide a `--verbose` CLI flag to enable DEBUG-level logging

---

## 6. Email Classification Categories

### Category Definitions

| Category | Description | Example Signals | Actionable? |
|----------|-------------|-----------------|-------------|
| **Needs Reply** | Email contains a direct question, request for input, or expects a response from the user | "Can you send me...", "What do you think about...", "Please confirm..." | Yes |
| **Bill to Pay** | Email contains an invoice, payment reminder, subscription renewal, or billing notice | "Invoice attached", "Payment due", "Your bill is ready", "Subscription renewal" | Yes |
| **Meeting Request** | Email proposes a meeting, includes calendar invite, or discusses scheduling | "Let's schedule", "Are you available", "Calendar invite", "Meeting on [date]" | Yes |
| **Deadline/Task Assigned** | Email assigns a task to the user or mentions a deadline/due date | "Please complete by", "Due date:", "Your action required by", "Task assigned to you" | Yes |
| **Approval Needed** | Email explicitly requests user approval, sign-off, or decision | "Please approve", "Awaiting your sign-off", "Need your approval on", "Can you authorize" | Yes |
| **Not Actionable** | Informational emails, newsletters, receipts (non-bill), confirmations, FYI messages | "For your information", "Receipt for your order", "Confirmation: Your request was processed", newsletters | No |

### Classification Logic

The LLM will receive a structured prompt with the email subject, sender, and body, and must return one of the above categories. The prompt should:
- Prioritize user-directed language ("you", "your") over general language
- Identify time-sensitive keywords (deadline, urgent, ASAP, due)
- Distinguish between informational receipts and bills requiring payment
- Recognize calendar-related keywords and phrasing
- Default to "Not Actionable" when genuinely ambiguous (conservative approach)

**Edge Cases:**
- Email contains multiple intents (e.g., asks a question AND mentions a deadline) → Classify as the most urgent category (Deadline > Approval > Meeting > Bill > Needs Reply)
- Email is a reply in an existing thread → Analyze in context of thread history if available (v1.0: analyze individually)
- Email is automated (e.g., GitHub notification) → Treat as informational unless it contains actionable keywords

---

## 7. Draft Reply Behavior

### Reply Generation Prompt Structure

When generating a draft reply for "Needs Reply" emails, the LLM receives:

```
You are a helpful email assistant drafting a reply on behalf of the user.

Original Email:
From: [sender]
Subject: [subject]
Body: [email body]

Task: Draft a casual, friendly reply that:
- Acknowledges the sender's request or question
- Provides a helpful response or asks clarifying questions if needed
- Keeps the tone conversational and warm
- Is concise (2-4 sentences)

Draft Reply:
```

### Reply Quality Standards

- **Tone:** Casual and friendly, not overly formal
- **Length:** 2-4 sentences (50-150 words)
- **Content:** Acknowledge the request, offer help or next steps
- **Avoid:**
  - Committing to specific dates/times without user confirmation
  - Making promises the user may not be able to keep
  - Including sensitive information
  - Being overly verbose

### Example Drafts

**Original:** "Hey, can you send me the Q4 report when you get a chance?"

**Draft Reply:**
```
[Auto-drafted by AI Email Agent - please review before sending]

Hey! Absolutely, I'll get that Q4 report over to you soon. Just need to pull together the final numbers. Should have it to you by end of day tomorrow—does that work?
```

**Original:** "Are you available for a quick call on Thursday afternoon?"

**Draft Reply:**
```
[Auto-drafted by AI Email Agent - please review before sending]

Hi! Thursday afternoon could work—let me check my calendar and get back to you with a specific time. What time zone are you in, and how long were you thinking?
```

---

## 8. Desktop Notification Behavior

### Notification Triggers

| Category | Notify by Default? | Priority Level | Rationale |
|----------|-------------------|----------------|-----------|
| Approval Needed | Yes | High | Time-sensitive; may block others |
| Deadline/Task Assigned | Yes | High | Time-sensitive; requires planning |
| Meeting Request | Yes | Medium-High | Scheduling coordination needed |
| Bill to Pay | Yes | Medium | Avoid late fees |
| Needs Reply | No (configurable) | Medium | Less urgent; can batch review |
| Not Actionable | No | N/A | No action needed |

### Notification Content

**Title:** `[Category] New Email`

**Body:**
```
From: [Sender Name]
Subject: [Email Subject - truncated to 60 chars]
```

**Action:** Clicking opens `https://mail.google.com/mail/u/0/#inbox/[email-id]`

### Rate Limiting

- Maximum 5 notifications per minute
- If 6+ high-priority emails arrive in <60 seconds, queue notifications at 1 every 12 seconds
- Optional (future): Batch notifications: "You have 3 new high-priority emails" with a summary

---

## 9. Technical Architecture

### 9.1 Tech Stack

- **Language:** Python 3.9+
- **Email API:** Gmail API v1 (REST)
- **Authentication:** OAuth 2.0 (offline access)
- **AI Model:** Ollama (local LLM server) with Mistral 7B default
- **Notifications:** `plyer` or `notify-py` (cross-platform)
- **Configuration:** YAML (`pyyaml`)
- **Logging:** Python `logging` module with `RotatingFileHandler`
- **Daemon Management:** Custom event loop with signal handling

### 9.2 System Components

```
┌─────────────────────────────────────────────────────────────┐
│                     AI Email Agent Daemon                    │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌───────────────┐      ┌──────────────┐                    │
│  │ Config Loader │      │ Logger       │                    │
│  └───────────────┘      └──────────────┘                    │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │             Main Event Loop                           │   │
│  │  1. Fetch unread emails (Gmail API)                   │   │
│  │  2. Pre-filter by category                            │   │
│  │  3. For each email:                                   │   │
│  │     - Classify via Ollama LLM                         │   │
│  │     - Star if actionable (Gmail API)                  │   │
│  │     - Draft reply if needed (Gmail API)               │   │
│  │     - Send notification if high-priority              │   │
│  │  4. Sleep for poll_interval                           │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ Gmail Client │  │ Ollama Client│  │ Notifier     │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│                                                               │
└─────────────────────────────────────────────────────────────┘

External Dependencies:
  - Gmail API (OAuth 2.0)
  - Ollama Server (localhost:11434)
  - OS Notification System (macOS/Linux/Windows)
```

### 9.3 Authentication Flow

1. **Initial Setup:**
   - User downloads OAuth 2.0 credentials from Google Cloud Console (`credentials.json`)
   - User places `credentials.json` in `~/.emailagent/`
   - On first run, agent opens browser for OAuth consent
   - Agent receives access + refresh tokens, stores in `~/.emailagent/token.json`

2. **Subsequent Runs:**
   - Agent reads `token.json`
   - Uses refresh token to obtain new access token when expired
   - No user interaction needed

3. **Security:**
   - `token.json` file permissions set to `600` (owner read/write only)
   - Tokens never logged or transmitted to external services

### 9.4 Ollama Integration

- **Assumption:** User has installed Ollama and pulled Mistral 7B (`ollama pull mistral:7b`)
- **API Endpoint:** `http://localhost:11434/api/generate` (default)
- **Request Format:**
  ```json
  {
    "model": "mistral:7b",
    "prompt": "[classification prompt]",
    "stream": false
  }
  ```
- **Response Parsing:** Extract classification category from LLM text response
- **Error Handling:**
  - Connection refused → Log error, skip email, continue
  - Timeout (30s) → Log error, mark email as unprocessed, continue
  - Invalid response → Log warning, default to "Not Actionable"

### 9.5 Gmail API Quota Management

- **Quota Limit:** 250 quota units/user/second, 1 billion/day
- **Fetch emails:** ~5 units per request
- **Modify (star):** ~5 units per email
- **Create draft:** ~10 units per draft
- **Expected usage (200 emails/day, 120s poll interval):**
  - Fetches: 720 polls/day × 5 units = 3,600 units
  - Stars: 200 emails × 5 units = 1,000 units
  - Drafts: ~50 emails × 10 units = 500 units
  - **Total: ~5,100 units/day** (well under limit)

---

## 10. Configuration Options

### 10.1 Configuration File Schema (`config.yaml`)

```yaml
# Polling behavior
poll_interval_seconds: 120  # How often to check for new emails

# Ollama LLM settings
ollama:
  model: "mistral:7b"  # Model name in Ollama
  api_url: "http://localhost:11434"  # Ollama server URL
  timeout_seconds: 30  # Max time to wait for LLM response

# Gmail API settings
gmail:
  credentials_path: "~/.emailagent/credentials.json"  # OAuth client credentials
  token_path: "~/.emailagent/token.json"  # OAuth tokens
  scopes:
    - "https://www.googleapis.com/auth/gmail.modify"
    - "https://www.googleapis.com/auth/gmail.compose"

# Notification settings
notifications:
  enabled: true
  notify_on_needs_reply: false  # Set true to notify for all "Needs Reply" emails
  rate_limit_per_minute: 5

# Logging settings
logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
  file_path: "~/.emailagent/agent.log"
  max_bytes: 10485760  # 10MB
  backup_count: 5

# Advanced settings
advanced:
  process_existing_unread_on_startup: false  # Set true to process all unread emails on first run
  max_emails_per_cycle: 50  # Limit emails processed in one cycle (prevent runaway)
```

### 10.2 Environment Variable Overrides

Users can override config values via environment variables:

- `EMAIL_AGENT_POLL_INTERVAL`
- `EMAIL_AGENT_OLLAMA_MODEL`
- `EMAIL_AGENT_LOG_LEVEL`
- `EMAIL_AGENT_NOTIFY_ON_NEEDS_REPLY`

---

## 11. Privacy and Security Considerations

### 11.1 Privacy-First Design

- **All AI processing occurs locally:** Email content never leaves the user's machine
- **No cloud AI services:** Mistral 7B runs via Ollama on localhost
- **No telemetry or analytics:** Agent does not phone home or send usage data
- **OAuth tokens stored locally:** Encrypted at rest by OS file permissions

### 11.2 Security Best Practices

- **File permissions:** All credential and token files set to `600` (owner-only read/write)
- **Log redaction:** Email body content and OAuth tokens excluded from logs
- **No automatic sending:** Drafts must be manually reviewed and sent by user
- **Read-only by default:** Agent only modifies emails to add stars and create drafts (no deletion, archiving, or forwarding)
- **OAuth scope minimization:** Only request `gmail.modify` and `gmail.compose` scopes (not `gmail.full`)

### 11.3 Threat Model

| Threat | Mitigation |
|--------|------------|
| OAuth token theft | Store tokens with `600` permissions; user must secure their device |
| Malicious email content (XSS, injection) | Sanitize email body before sending to LLM; treat LLM output as untrusted text |
| LLM model tampering | User responsible for verifying Ollama model integrity |
| Unintended email modification | Agent only stars and drafts; no destructive actions |
| API quota exhaustion (DoS) | Respect rate limits; max emails per cycle; exponential backoff on errors |

### 11.4 Compliance Considerations

- **GDPR/CCPA:** All email processing is local; user is data controller. No third-party data sharing.
- **Data retention:** Agent does not store email content persistently; only processes in-memory. Logs may contain metadata (email IDs, senders) per configured retention.

---

## 12. Out of Scope / Future Considerations

### Out of Scope for v1.0

- **Multi-account support:** Single Gmail account only
- **Email providers beyond Gmail:** No Outlook, iCloud, IMAP support
- **Graphical user interface:** CLI/daemon only
- **Mobile notifications:** Desktop only
- **Auto-send replies:** User must manually review and send all drafts
- **Custom classification rules:** Fixed categories; no user-defined rules
- **Thread context analysis:** Each email analyzed independently (not in thread context)
- **Calendar integration:** Agent suggests meeting times but does not modify calendar
- **Email archiving or deletion:** Agent only stars; does not archive, delete, or move emails
- **Collaborative features:** No shared inboxes or team accounts

### Future Enhancements (Post-v1.0)

- **Learning from user feedback:** Track which starred emails are un-starred by user; retrain classifier
- **Confidence scores:** Display LLM confidence in classification; prompt user review for low-confidence cases
- **Thread-aware classification:** Analyze email in context of conversation thread
- **Custom categories:** Allow user to define additional actionable categories
- **Smart batching:** Group related notifications (e.g., "3 new meeting requests")
- **Web dashboard:** Simple web UI to view agent activity, stats, and override classifications
- **Email templates:** Pre-defined reply templates for common scenarios
- **Multi-model support:** Allow switching between Ollama models per classification type (speed vs. accuracy)
- **Sandbox mode:** Dry-run mode that logs actions but doesn't modify Gmail
- **Integration with task managers:** Auto-create tasks in Todoist, Asana, etc., for actionable emails
- **Voice notifications:** Text-to-speech announcements for high-priority emails
- **Email summarization:** Generate daily digest of actionable items

---

## 13. Success Criteria and KPIs

### Quantitative Metrics

| Metric | Target | Measurement Method |
|--------|--------|-------------------|
| Classification precision (actionable) | ≥85% | User manually reviews 100 starred emails; count true positives |
| Classification recall (actionable) | ≥80% | User manually reviews 100 unstarred emails; count false negatives |
| Processing time (200 emails) | ≤30 minutes | Log timestamp at start and end of processing cycle |
| Notification dismissal rate | ≤10% | Track notification clicks vs. immediate dismissals (if telemetry added) |
| Draft acceptance rate | ≥60% | User reports how often they send drafts with minor/no edits |
| Daemon uptime | ≥99% over 30 days | Monitor crash rate and restart frequency |

### Qualitative Success Factors

- User reports feeling "in control" of inbox without constant monitoring
- User trusts that no important email is missed
- User experiences reduced email-related stress and anxiety
- User recommends tool to peers with similar email volume

### Launch Criteria

Before v1.0 release, the following must be verified:

1. ✅ OAuth authentication flow works end-to-end on macOS, Linux, Windows
2. ✅ Agent successfully fetches, classifies, and stars 100+ test emails without errors
3. ✅ Draft replies are generated in Gmail Drafts and properly threaded
4. ✅ Desktop notifications appear on all supported platforms
5. ✅ Daemon handles SIGTERM/SIGINT gracefully without data loss
6. ✅ Configuration file validation catches common user errors
7. ✅ Logs do not contain sensitive email content or OAuth tokens
8. ✅ Agent respects Gmail API rate limits under high load (200+ emails)
9. ✅ Classification accuracy ≥80% on diverse test email corpus
10. ✅ README and setup documentation enable non-technical user to install and run

---

## 14. Dependencies and Assumptions

### External Dependencies

- **Python 3.9+** installed on user's system
- **Ollama** installed and running with Mistral 7B model pulled
- **Gmail account** with OAuth 2.0 credentials configured in Google Cloud Console
- **Desktop environment** with notification support (macOS, Linux w/ libnotify, Windows 10+)
- **Internet connection** to reach Gmail API

### Assumptions

- User has basic command-line proficiency
- User's machine has sufficient resources (4GB+ RAM, 10GB+ disk for Mistral 7B)
- User is comfortable with OAuth consent flow
- User's Gmail account has <10,000 unread emails on first run (reasonable initial processing)
- User's email is primarily in English (Mistral 7B performs best on English; multilingual support is stretch goal)

### Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| Ollama model performance degradation on low-end hardware | High | Medium | Document minimum specs; allow model swap to smaller/faster model |
| Gmail API quota exceeded | High | Low | Implement rate limiting, backoff, and max emails per cycle |
| User receives 500+ emails/day (extreme volume) | Medium | Low | Implement max_emails_per_cycle cap; document volume limits |
| Classification accuracy below 80% | High | Medium | Provide feedback mechanism; iterate on prompt engineering |
| OAuth token refresh fails | High | Low | Graceful error with clear user instructions to re-authenticate |
| Notification spam annoys user | Medium | Medium | Rate limiting + configurable notification rules |

---

## 15. Acceptance Criteria

The AI Email Agent is considered complete and ready for v1.0 release when:

### Core Functionality
- ✅ Daemon runs continuously and polls Gmail at configured interval
- ✅ Pre-filters Gmail categories (Promotions, Social, Updates, Forums) correctly
- ✅ Classifies emails into 6 categories with ≥80% precision and recall
- ✅ Stars actionable emails in Gmail
- ✅ Generates contextual draft replies for "Needs Reply" emails
- ✅ Sends desktop notifications for high-priority categories
- ✅ Respects Gmail API rate limits and handles errors gracefully

### Configuration and Control
- ✅ Reads configuration from YAML file with sensible defaults
- ✅ Supports environment variable overrides
- ✅ Validates configuration on startup with clear error messages
- ✅ Handles SIGTERM/SIGINT for graceful shutdown
- ✅ Prevents multiple daemon instances via PID file

### Security and Privacy
- ✅ OAuth tokens stored with `600` file permissions
- ✅ Email content never sent to external services
- ✅ Logs exclude email body content and OAuth tokens
- ✅ All AI processing happens locally via Ollama

### Observability
- ✅ Logs daemon lifecycle events (start, stop, errors)
- ✅ Logs classification results and actions taken
- ✅ Log rotation prevents unbounded disk usage
- ✅ Logs are human-readable and useful for debugging

### Documentation
- ✅ README with installation, setup, and usage instructions
- ✅ Configuration reference with all options documented
- ✅ Troubleshooting guide for common issues
- ✅ Example configuration file

### Testing
- ✅ Unit tests for classification logic
- ✅ Integration tests for Gmail API interactions
- ✅ End-to-end test with 100+ diverse test emails
- ✅ Manual testing on macOS, Linux, and Windows

---

## 16. Glossary

| Term | Definition |
|------|------------|
| **Actionable Email** | An email requiring user attention or action (categories: Needs Reply, Bill to Pay, Meeting Request, Deadline/Task, Approval Needed) |
| **Daemon** | A long-running background process that operates without direct user interaction |
| **Ollama** | A local LLM inference server that runs models like Mistral, Llama, etc., on user's hardware |
| **Pre-filter** | The process of excluding emails from AI analysis based on Gmail categories (Promotions, Social, etc.) |
| **LLM** | Large Language Model - an AI model trained on text data to understand and generate natural language |
| **OAuth 2.0** | An authorization framework allowing third-party applications to access user data without exposing passwords |
| **Poll Interval** | The time (in seconds) between Gmail API requests to check for new unread emails |
| **Starring** | Adding the Gmail "star" label to an email for visibility and filtering |

---

## Appendix A: Example Classification Prompts

### Classification Prompt Template

```
You are an email classification assistant. Analyze the following email and classify it into exactly one category.

Categories:
- Needs Reply: Email asks a question or requests input from the recipient
- Bill to Pay: Email contains an invoice, payment reminder, or billing notice
- Meeting Request: Email proposes a meeting or discusses scheduling
- Deadline/Task Assigned: Email assigns a task or mentions a deadline
- Approval Needed: Email requests approval, sign-off, or authorization
- Not Actionable: Email is informational only (newsletters, receipts, confirmations)

Email:
From: {sender}
Subject: {subject}
Body: {body}

Respond with only the category name. No explanation.
Category:
```

### Reply Draft Prompt Template

```
You are a helpful email assistant. Draft a casual, friendly reply to the following email.

Original Email:
From: {sender}
Subject: {subject}
Body: {body}

Guidelines:
- Acknowledge the sender's question or request
- Keep the tone conversational and warm
- Be concise (2-4 sentences)
- Do not commit to specific dates or make promises without hedging ("I'll check and get back to you")

Draft Reply:
```

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-02-07 | Product Team | Initial PRD based on finalized requirements |

---

**End of Document**
