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
        """Process a single Jira issue automatically. Returns a result dict."""
        try:
            # Get issue details
            issue_details = self.jira.get_issue_details(issue.key)
            issue_type = issue_details.get('type', 'Issue')
            summary = issue_details.get('summary', '')
            description = issue_details.get('description', '')
            ticket_context = f"[{issue_type}] {summary}\n\n{description}".strip()

            file_path = issue_details.get('file_path')
            action = 'modify'
            decision_reason = ''

            # If no file path was explicitly specified on the ticket, locate it automatically
            if not file_path:
                file_tree = self.github.list_files()
                decision = self.ai_fixer.identify_target_file(
                    summary, description, issue_type, file_tree
                )
                action = decision['action']
                file_path = decision['file_path']
                decision_reason = decision['reason']

                if action == 'skip' or not file_path:
                    print(f"Skipping {issue.key}: {decision_reason or 'Not an actionable code change.'}")
                    self.processed_issues.add(issue.key)
                    return {
                        'issue_key': issue.key,
                        'status': 'skipped',
                        'file_path': None,
                        'pr_url': None,
                        'reason': decision_reason or 'Not an actionable code change.',
                    }

            current_code = self.github.get_file_content(file_path)
            if current_code is None and action == 'modify':
                # File didn't exist yet; create it if AI asked to work on this path
                action = 'create'

            # Analyze the issue
            analysis = self.ai_fixer.analyze_issue(ticket_context)

            # Generate code fix or new file content (raw file content only)
            code_fix = self.ai_fixer.generate_code_fix(
                current_code,
                ticket_context,
                file_path=file_path,
            )
            if not code_fix or not code_fix.strip():
                raise ValueError(f"AI returned empty code output for {issue.key}.")

            # Validate the solution
            validation = self.ai_fixer.validate_solution(code_fix, ticket_context)

            # Create a new branch (or reuse if retrying)
            branch_name = f"fix/{issue.key}"
            self.github.create_branch(branch_name)

            # Commit changes (creates new file or updates existing file)
            committed = self.github.commit_changes(
                branch_name,
                file_path,
                code_fix,
                f"{issue_type} {issue.key}: {summary}"
            )
            if not committed:
                raise RuntimeError(f"Failed to commit changes for {issue.key} to branch '{branch_name}'.")

            # Create pull request
            action_label = "Created" if action == 'create' else "Modified"
            pr_body = (
                f"Resolves #{issue.key} ({issue_type})\n\n"
                f"### File {action_label}\n`{file_path}`\n\n"
                + (f"### File Selection\n{decision_reason}\n\n" if decision_reason else "")
                + f"### Analysis\n{analysis}\n\n"
                + f"### Validation\n{validation}\n"
            )
            pr_url = self.github.create_pull_request(
                branch_name,
                f"[{issue_type}] {issue.key}: {summary}",
                pr_body,
            )
            if not pr_url:
                raise RuntimeError(f"Failed to create pull request for {issue.key}.")

            # Update Jira issue status
            self.jira.update_issue_status(issue.key, "In Progress")

            # Send success notification
            self.email.send_success_notification(issue.key, pr_url)

            self.processed_issues.add(issue.key)
            return {
                'issue_key': issue.key,
                'status': 'success',
                'file_path': file_path,
                'pr_url': pr_url,
                'reason': decision_reason,
            }

        except Exception as e:
            print(f"Error processing issue {issue.key}: {str(e)}")
            self.email.send_failure_notification(issue.key, str(e))
            return {
                'issue_key': issue.key,
                'status': 'failed',
                'file_path': None,
                'pr_url': None,
                'reason': str(e),
            }

    def process_pending_issues(self, retry_delay=60):
        """Fetch and process all pending Jira issues once. Returns a list of result dicts."""
        results = []
        issues = self.jira.get_new_issues()

        for issue in issues:
            if issue.key in self.processed_issues:
                continue

            retries = 0
            result = None
            while retries < MAX_RETRIES:
                result = self.process_issue(issue)
                if result['status'] in ('success', 'skipped'):
                    break
                retries += 1
                if retries < MAX_RETRIES and retry_delay > 0:
                    time.sleep(retry_delay)

            results.append(result)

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