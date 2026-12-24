from github import Github
import git
import os
from config import Config, GITHUB_TOKEN, GITHUB_REPO

class GitHubHandler:
    def __init__(self):
        self.github = Github(GITHUB_TOKEN)
        self.repo = self.github.get_repo(GITHUB_REPO)
        self.local_repo = None

    def set_repository(self, repo_name):
        """Set the repository to work with."""
        try:
            self.repo = self.github.get_repo(repo_name)
            return True
        except Exception as e:
            raise Exception(f"Failed to set repository: {str(e)}")

    def get_user_repositories(self):
        """Get list of repositories accessible to the user."""
        try:
            user = self.github.get_user()
            repos = user.get_repos()
            return [{'name': repo.full_name, 'url': repo.clone_url} for repo in repos]
        except Exception as e:
            raise Exception(f"Failed to fetch repositories: {str(e)}")

    def clone_repository(self, local_path):
        """Clone the repository to a local path."""
        try:
            self.local_repo = git.Repo.clone_from(
                self.repo.clone_url,
                local_path,
                branch=Config.GITHUB_BRANCH
            )
            return True
        except Exception as e:
            raise Exception(f"Failed to clone repository: {str(e)}")

    def create_branch(self, branch_name):
        """Create a new branch from main."""
        main_branch = self.repo.default_branch
        ref = self.repo.get_git_ref(f"heads/{main_branch}")
        self.repo.create_git_ref(f"refs/heads/{branch_name}", ref.object.sha)
        return branch_name

    def apply_changes(self, file_path, changes):
        """Apply changes to a specific file."""
        try:
            with open(file_path, 'w') as f:
                f.write(changes)
            self.local_repo.index.add([file_path])
            return True
        except Exception as e:
            raise Exception(f"Failed to apply changes: {str(e)}")

    def commit_changes(self, branch_name, file_path, content, commit_message):
        """Commit changes to a file in the specified branch."""
        try:
            # Get the current content of the file
            file = self.repo.get_contents(file_path, ref=branch_name)

            # Update the file
            self.repo.update_file(
                path=file_path,
                message=commit_message,
                content=content,
                sha=file.sha,
                branch=branch_name
            )
            return True
        except Exception as e:
            print(f"Error committing changes: {str(e)}")
            return False

    def push_changes(self):
        """Push changes to the remote repository."""
        try:
            self.local_repo.remote().push()
            return True
        except Exception as e:
            raise Exception(f"Failed to push changes: {str(e)}")

    def create_pull_request(self, branch_name, title, description):
        """Create a pull request from the specified branch."""
        try:
            pr = self.repo.create_pull(
                title=title,
                body=description,
                head=branch_name,
                base=self.repo.default_branch
            )
            return pr.html_url
        except Exception as e:
            print(f"Error creating pull request: {str(e)}")
            return None

    def get_file_content(self, file_path, branch=None):
        """Get the content of a file from the repository."""
        try:
            contents = self.repo.get_contents(file_path, ref=branch)
            return contents.decoded_content.decode('utf-8')
        except Exception as e:
            print(f"Error getting file content: {str(e)}")
            return None

    def cleanup(self, local_path):
        """Clean up the local repository."""
        try:
            if os.path.exists(local_path):
                import shutil
                shutil.rmtree(local_path)
            return True
        except Exception as e:
            raise Exception(f"Failed to cleanup: {str(e)}")