import os
import tempfile
import time
from datetime import datetime
from config import Config, POLLING_INTERVAL, MAX_RETRIES
from jira_handler import JiraHandler
from ai_fixer import AIFixer
from github_handler import GitHubHandler
from email_notifier import EmailNotifier

class BugFixerAI:
    def __init__(self, repo_name=None):
        if repo_name:
            Config.GITHUB_REPO = repo_name

        # First validate configuration
        Config.validate()

        print("Initializing BugFixerAI...")

        # Initialize components with connection testing
        print("Testing Jira connection...")
        self.jira = JiraHandler()
        jira_info = self.jira.test_connection()
        print(f"✓ Connected to Jira server: {jira_info['baseUrl']} (version {jira_info['version']})")

        print("Initializing AI components...")
        self.ai_fixer = AIFixer()
        print("✓ AI components initialized")

        print("Testing GitHub connection...")
        self.github = GitHubHandler(repo_name=repo_name)
        print("✓ GitHub connection established")

        print("Testing email configuration...")
        self.email = EmailNotifier()
        print("✓ Email configuration verified")

        self.processed_issues = set()
        print("Initialization complete!")

    def process_issue(self, issue):
        """Process a single Jira issue."""
        try:
            # Get issue details
            issue_details = self.jira.get_issue_details(issue.key)
            file_path = issue_details.get('file_path')
            if not file_path:
                raise ValueError(
                    f"Could not determine target file path for {issue.key}. "
                    "Add a label like 'file:src/path.py' or mention 'File: src/path.py' in the description."
                )

            current_code = self.github.get_file_content(file_path)
            if current_code is None:
                raise ValueError(f"Could not fetch '{file_path}' from GitHub for {issue.key}.")

            # Analyze the issue
            analysis = self.ai_fixer.analyze_issue(issue_details['description'])

            # Generate code fix (raw file content only)
            code_fix = self.ai_fixer.generate_code_fix(
                current_code,
                issue_details['description']
            )
            if not code_fix or not code_fix.strip():
                raise ValueError(f"AI returned empty code fix for {issue.key}.")

            # Validate the solution
            validation = self.ai_fixer.validate_solution(code_fix, issue_details['description'])

            # Create a new branch (or reuse if retrying)
            branch_name = f"fix/{issue.key}"
            self.github.create_branch(branch_name)

            # Commit changes
            committed = self.github.commit_changes(
                branch_name,
                file_path,
                code_fix,
                f"Fix for {issue.key}: {issue_details['summary']}"
            )
            if not committed:
                raise RuntimeError(f"Failed to commit changes for {issue.key} to branch '{branch_name}'.")

            # Create pull request
            pr_body = (
                f"Fixes #{issue.key}\n\n"
                f"### File Modified\n`{file_path}`\n\n"
                f"### Analysis\n{analysis}\n\n"
                f"### Validation\n{validation}\n"
            )
            pr_url = self.github.create_pull_request(
                branch_name,
                f"Fix: {issue_details['summary']}",
                pr_body,
            )
            if not pr_url:
                raise RuntimeError(f"Failed to create pull request for {issue.key}.")

            # Update Jira issue status
            self.jira.update_issue_status(issue.key, "In Progress")

            # Send success notification
            self.email.send_success_notification(issue.key, pr_url)

            self.processed_issues.add(issue.key)
            return pr_url

        except Exception as e:
            print(f"Error processing issue {issue.key}: {str(e)}")
            self.email.send_failure_notification(issue.key, str(e))
            return None

    def process_pending_issues(self):
        """Fetch and process all pending Jira issues once. Returns a list of result dicts."""
        results = []
        issues = self.jira.get_new_issues()

        for issue in issues:
            if issue.key in self.processed_issues:
                continue

            retries = 0
            pr_url = None
            while retries < MAX_RETRIES:
                pr_url = self.process_issue(issue)
                if pr_url:
                    break
                retries += 1
                if retries < MAX_RETRIES:
                    time.sleep(60)  # Wait 1 minute between retries

            results.append({
                'issue_key': issue.key,
                'status': 'success' if pr_url else 'failed',
                'pr_url': pr_url,
            })

        return results

    def run(self):
        """Main execution loop."""
        print("Starting BugFixerAI...")

        while True:
            try:
                self.process_pending_issues()
                time.sleep(POLLING_INTERVAL)

            except Exception as e:
                print(f"Error in main loop: {str(e)}")
                time.sleep(60)  # Wait 1 minute before retrying

if __name__ == "__main__":
    try:
        # Create and run the application
        bug_fixer = BugFixerAI()
        bug_fixer.run()
    except Exception as e:
        print(f"\nError: {str(e)}")
        print("\nPlease fix the configuration issues and try again.")