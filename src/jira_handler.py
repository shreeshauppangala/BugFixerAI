from jira import JIRA
from config import JIRA_URL, JIRA_USERNAME, JIRA_API_TOKEN

class JiraHandler:
    def __init__(self):
        self.jira = JIRA(
            server=JIRA_URL,
            basic_auth=(JIRA_USERNAME, JIRA_API_TOKEN)
        )

    def get_new_issues(self):
        """Fetch new issues that need to be processed."""
        jql_query = 'project = YOUR_PROJECT AND status = "To Do" AND labels = "auto-fix"'
        return self.jira.search_issues(jql_query)

    def get_issue_details(self, issue_key):
        """Get detailed information about a specific issue."""
        issue = self.jira.issue(issue_key, fields='description,summary,labels')
        return {
            'key': issue.key,
            'summary': issue.fields.summary,
            'description': issue.fields.description,
            'labels': issue.fields.labels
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
            issues = self.jira.search_issues(jql_query)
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