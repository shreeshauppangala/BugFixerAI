import re
from jira import JIRA
from config import JIRA_URL, JIRA_USERNAME, JIRA_API_TOKEN, JIRA_PROJECT

class JiraHandler:
    def __init__(self):
        self.jira = JIRA(
            server=JIRA_URL,
            basic_auth=(JIRA_USERNAME, JIRA_API_TOKEN)
        )

    @staticmethod
    def _extract_file_path(description, labels):
        """Extract a target repository file path from issue labels or description."""
        for label in labels or []:
            if label.startswith(('file:', 'path:')):
                candidate = label.split(':', 1)[1].strip()
                if candidate:
                    return candidate

        text = description or ''
        # Explicit markers such as "File: src/app.py" or "file_path: src/app.py"
        match = re.search(
            r'(?:file[_\s-]*path|file)\s*[:=]\s*`?([^\s`]+)`?',
            text,
            re.IGNORECASE,
        )
        if match:
            return match.group(1).strip().strip('.,;:')

        # Fallback: first backticked path-like token containing a slash or extension
        match = re.search(r'`([A-Za-z0-9_./-]+\.[A-Za-z0-9]+)`', text)
        if match:
            return match.group(1).strip()

        return None

    def _run_jql(self, jql_query):
        """Run a JQL query using the Cloud search/jql API when on Jira Cloud."""
        if getattr(self.jira, '_is_cloud', False):
            return self.jira.enhanced_search_issues(jql_query)
        return self.jira.search_issues(jql_query)

    def get_new_issues(self):
        """Fetch all 'To Do' issues in the project regardless of type or label."""
        if not JIRA_PROJECT:
            raise ValueError("JIRA_PROJECT is not set in .env file")
        jql_query = f'project = "{JIRA_PROJECT}" AND status = "To Do"'
        return self._run_jql(jql_query)

    def get_issue_details(self, issue_key):
        """Get detailed information about a specific issue."""
        issue = self.jira.issue(issue_key, fields='description,summary,labels,issuetype')
        description = issue.fields.description or ''
        labels = list(issue.fields.labels or [])
        issue_type = issue.fields.issuetype.name if getattr(issue.fields, 'issuetype', None) else 'Issue'
        return {
            'key': issue.key,
            'type': issue_type,
            'summary': issue.fields.summary,
            'description': description,
            'labels': labels,
            'file_path': self._extract_file_path(description, labels),
        }

    def update_issue_status(self, issue_key, new_status):
        """Update the status of an issue."""
        transitions = self.jira.transitions(issue_key)
        for transition in transitions:
            if transition['to']['name'] == new_status:
                self.jira.transition_issue(issue_key, transition['id'])
                return True
        return False

    def add_comment(self, issue_key, comment):
        """Add a comment to an issue."""
        self.jira.add_comment(issue_key, comment)

    def get_available_accounts(self):
        """Get list of available Jira accounts."""
        try:
            # In a real implementation, this would fetch from a secure storage
            # For now, we'll return the configured account
            return [{
                'name': JIRA_USERNAME,
                'url': JIRA_URL
            }]
        except Exception as e:
            raise Exception(f"Failed to fetch Jira accounts: {str(e)}")

    def get_issue(self, issue_key):
        """Fetch a Jira issue by its key."""
        try:
            issue = self.jira.issue(issue_key, fields='summary,description,status')
            return {
                'key': issue.key,
                'summary': issue.fields.summary,
                'description': issue.fields.description,
                'status': issue.fields.status.name
            }
        except Exception as e:
            raise Exception(f"Failed to fetch Jira issue {issue_key}: {str(e)}")

    def search_issues(self, jql_query):
        """Search for issues using JQL query."""
        try:
            issues = self._run_jql(jql_query)
            return [issue.key for issue in issues]
        except Exception as e:
            raise Exception(f"Failed to search issues: {str(e)}")

    def test_connection(self):
        """Test the Jira connection and return server info."""
        try:
            server_info = self.jira.server_info()
            return {
                'baseUrl': server_info.get('baseUrl'),
                'version': server_info.get('version'),
                'buildNumber': server_info.get('buildNumber')
            }
        except Exception as e:
            raise Exception(f"Failed to connect to Jira server: {str(e)}")