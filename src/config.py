import os
from dotenv import load_dotenv
from urllib.parse import urlparse

# Load environment variables
load_dotenv()

# Jira configuration
JIRA_URL = os.getenv('JIRA_URL')
JIRA_USERNAME = os.getenv('JIRA_USERNAME')
JIRA_API_TOKEN = os.getenv('JIRA_API_TOKEN')
JIRA_PROJECT = os.getenv('JIRA_PROJECT')

# GitHub configuration
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
GITHUB_REPO = os.getenv('GITHUB_REPO', 'your-org/your-repo')

# Gemini configuration
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-3.8-flash')

# Email configuration
SMTP_SERVER = os.getenv('SMTP_SERVER')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
SMTP_USERNAME = os.getenv('SMTP_USERNAME')
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD')
NOTIFICATION_EMAIL = os.getenv('NOTIFICATION_EMAIL')

# Application settings
POLLING_INTERVAL = int(os.getenv('POLLING_INTERVAL', '300'))  # 5 minutes default
MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))

class Config:
    # Jira Configuration
    JIRA_URL = JIRA_URL
    JIRA_USERNAME = JIRA_USERNAME
    JIRA_API_TOKEN = JIRA_API_TOKEN
    JIRA_PROJECT = JIRA_PROJECT

    # GitHub Configuration
    GITHUB_TOKEN = GITHUB_TOKEN
    GITHUB_REPO = GITHUB_REPO
    GITHUB_BRANCH = os.getenv('GITHUB_BRANCH', 'main')

    # Gemini Configuration
    GEMINI_API_KEY = GEMINI_API_KEY
    GEMINI_MODEL = GEMINI_MODEL

    # Email Configuration
    SMTP_SERVER = SMTP_SERVER
    SMTP_PORT = SMTP_PORT
    SMTP_USERNAME = SMTP_USERNAME
    SMTP_PASSWORD = SMTP_PASSWORD
    NOTIFICATION_EMAIL = NOTIFICATION_EMAIL

    # Application settings
    POLLING_INTERVAL = POLLING_INTERVAL
    MAX_RETRIES = MAX_RETRIES

    @classmethod
    def _validate_url(cls, url, url_name):
        """Validate a URL and add scheme if missing."""
        if not url:
            raise ValueError(f"{url_name} is not set in .env file")

        # Add https:// if no scheme is provided
        if not url.startswith(('http://', 'https://')):
            url = f'https://{url}'

        try:
            result = urlparse(url)
            if not all([result.scheme, result.netloc]):
                raise ValueError(f"Invalid {url_name}: {url}")
            return url
        except Exception as e:
            raise ValueError(f"Invalid {url_name}: {url}. Error: {str(e)}")

    @classmethod
    def validate(cls):
        """Validate that all required environment variables are set and properly formatted."""
        errors = []

        # Validate Jira configuration
        try:
            cls.JIRA_URL = cls._validate_url(cls.JIRA_URL, "JIRA_URL")
        except ValueError as e:
            errors.append(str(e))

        if not cls.JIRA_USERNAME:
            errors.append("JIRA_USERNAME is not set in .env file")
        if not cls.JIRA_API_TOKEN:
            errors.append("JIRA_API_TOKEN is not set in .env file")
        if not cls.JIRA_PROJECT:
            errors.append("JIRA_PROJECT is not set in .env file")

        # Validate GitHub configuration
        if not cls.GITHUB_TOKEN:
            errors.append("GITHUB_TOKEN is not set in .env file")
        if not cls.GITHUB_REPO:
            errors.append("GITHUB_REPO is not set in .env file")

        # Validate Gemini configuration
        if not cls.GEMINI_API_KEY:
            errors.append("GEMINI_API_KEY is not set in .env file")

        # Validate Email configuration
        if not cls.SMTP_SERVER or not cls.SMTP_SERVER.strip():
            errors.append("SMTP_SERVER is not set in .env file")
        elif '://' in cls.SMTP_SERVER:
            errors.append("SMTP_SERVER must be a hostname (e.g. smtp.gmail.com), not a URL")
        else:
            cls.SMTP_SERVER = cls.SMTP_SERVER.strip()

        if not cls.SMTP_USERNAME:
            errors.append("SMTP_USERNAME is not set in .env file")
        if not cls.SMTP_PASSWORD:
            errors.append("SMTP_PASSWORD is not set in .env file")
        if not cls.NOTIFICATION_EMAIL:
            errors.append("NOTIFICATION_EMAIL is not set in .env file")

        try:
            if not isinstance(cls.SMTP_PORT, int) or not (0 <= cls.SMTP_PORT <= 65535):
                errors.append("SMTP_PORT must be a valid port number between 0 and 65535")
        except (TypeError, ValueError):
            errors.append("SMTP_PORT must be a valid integer")

        if errors:
            error_message = "\n".join(errors)
            raise ValueError(f"Configuration errors found:\n{error_message}\n\nPlease update your .env file with the correct values.")