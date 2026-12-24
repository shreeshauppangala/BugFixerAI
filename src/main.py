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
    def __init__(self):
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
        self.github = GitHubHandler()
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

            # Analyze the issue
            analysis = self.ai_fixer.analyze_issue(issue_details['description'])

            # Generate code fix
            code_fix = self.ai_fixer.generate_code_fix(
                self.github.get_file_content(issue_details['file_path']),
                issue_details['description']
            )

            # Validate the solution
            validation = self.ai_fixer.validate_solution(code_fix, issue_details['description'])

            # Create a new branch
            branch_name = f"fix/{issue.key}"
            self.github.create_branch(branch_name)

            # Commit changes
            self.github.commit_changes(
                branch_name,
                issue_details['file_path'],
                code_fix,
                f"Fix for {issue.key}: {issue_details['summary']}"
            )

            # Create pull request
            pr_url = self.github.create_pull_request(
                branch_name,
                f"Fix: {issue_details['summary']}",
                f"""
                Fixes #{issue.key}

                {analysis}

                Changes made:
                {code_fix}

                Validation:
                {validation}
                """
            )

            # Update Jira issue status
            self.jira.update_issue_status(issue.key, "In Progress")

            # Send success notification
            self.email.send_success_notification(issue.key, pr_url)

            return True

        except Exception as e:
            print(f"Error processing issue {issue.key}: {str(e)}")
            self.email.send_failure_notification(issue.key, str(e))
            return False

    def run(self):
        """Main execution loop."""
        print("Starting BugFixerAI...")

        while True:
            try:
                # Get new issues
                issues = self.jira.get_new_issues()

                for issue in issues:
                    retries = 0
                    while retries < MAX_RETRIES:
                        if self.process_issue(issue):
                            break
                        retries += 1
                        time.sleep(60)  # Wait 1 minute between retries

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