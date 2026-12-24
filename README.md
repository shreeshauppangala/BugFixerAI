# BugFixerAI

An AI-powered system that automatically fixes code issues based on Jira tickets, creates pull requests, and provides email notifications.

## Features

- Automatic Jira issue processing
- AI-powered code analysis and fixing
- Automated pull request creation
- Email notifications for success/failure
- Configurable settings via environment variables

## Setup

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file with the following variables:
   ```
   JIRA_URL=your_jira_url
   JIRA_USERNAME=your_username
   JIRA_API_TOKEN=your_api_token
   JIRA_PROJECT=your_project_key
   GITHUB_TOKEN=your_github_token
   GITHUB_REPO=your-org/your-repo
   GEMINI_API_KEY=your_gemini_api_key
   GEMINI_MODEL=gemini-3.8-flash
   SMTP_SERVER=your_smtp_server
   SMTP_PORT=your_smtp_port
   SMTP_USERNAME=your_email
   SMTP_PASSWORD=your_email_password
   NOTIFICATION_EMAIL=your_notification_email
   ```

## Usage

Run the main script:
```bash
python src/main.py
```

The system will:
1. Monitor for new Jira issues
2. Analyze the issue description
3. Generate and apply code fixes
4. Create a pull request
5. Send email notifications about the results

## Project Structure

- `src/` - Main source code
  - `main.py` - Entry point
  - `jira_handler.py` - Jira integration
  - `ai_fixer.py` - AI code fixing logic
  - `github_handler.py` - GitHub integration
  - `email_notifier.py` - Email notification system
  - `config.py` - Configuration management