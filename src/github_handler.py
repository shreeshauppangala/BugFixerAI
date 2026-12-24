from github import Github, GithubException, GithubObject
import git
import os
from config import Config, GITHUB_TOKEN, GITHUB_REPO

class GitHubHandler:
    def __init__(self, repo_name=None, load_repo=True):
        self.github = Github(GITHUB_TOKEN)
        self.repo = None
        if load_repo:
            target_repo = repo_name or Config.GITHUB_REPO or GITHUB_REPO
            if target_repo:
                self.repo = self.github.get_repo(target_repo)
        self.local_repo = None

    def _require_repo(self):
        """Ensure a target repository has been loaded before repo operations."""
        if self.repo is None:
            raise ValueError("No GitHub repository selected. Call set_repository() first.")
        return self.repo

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
        """Create a new branch from the default branch, or reuse it if it exists."""
        repo = self._require_repo()
        main_branch = repo.default_branch
        ref = repo.get_git_ref(f"heads/{main_branch}")
        try:
            repo.create_git_ref(f"refs/heads/{branch_name}", ref.object.sha)
        except GithubException as e:
            if e.status == 422:
                # Branch already exists (e.g., on retry); reuse it.
                repo.get_git_ref(f"heads/{branch_name}")
            else:
                raise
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

    def list_files(self, max_files=500):
        """Return a list of non-ignored repository file paths on the default branch."""
        repo = self._require_repo()
        try:
            ref = repo.get_git_ref(f"heads/{repo.default_branch}")
            tree = repo.get_git_tree(ref.object.sha, recursive=True)
        except GithubException as e:
            if e.status in (404, 409):
                # Empty repository or missing default branch
                return []
            raise

        ignored_dirs = (
            '.git/', 'node_modules/', 'venv/', '.venv/', '__pycache__/',
            'dist/', 'build/', '.next/', '.cache/',
        )
        ignored_exts = (
            '.png', '.jpg', '.jpeg', '.gif', '.ico', '.svg', '.webp',
            '.pdf', '.zip', '.tar', '.gz', '.woff', '.woff2', '.ttf',
            '.eot', '.mp4', '.mp3', '.pyc', '.so', '.dylib', '.dll', '.lock',
        )
        files = []
        for item in tree.tree:
            if item.type != 'blob':
                continue
            path = item.path
            if path.startswith(ignored_dirs) or any(f'/{d}' in f'/{path}' for d in ignored_dirs):
                continue
            if path.lower().endswith(ignored_exts):
                continue
            files.append(path)
            if len(files) >= max_files:
                break
        return files

    def commit_changes(self, branch_name, file_path, content, commit_message):
        """Create or update a file in the specified branch."""
        try:
            repo = self._require_repo()
            if file_path.startswith('/') or '..' in file_path.split('/'):
                raise ValueError(f"Unsafe file path: {file_path}")

            try:
                file = repo.get_contents(file_path, ref=branch_name)
                repo.update_file(
                    path=file_path,
                    message=commit_message,
                    content=content,
                    sha=file.sha,
                    branch=branch_name
                )
            except GithubException as e:
                if e.status == 404:
                    repo.create_file(
                        path=file_path,
                        message=commit_message,
                        content=content,
                        branch=branch_name
                    )
                else:
                    raise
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
            repo = self._require_repo()
            pr = repo.create_pull(
                title=title,
                body=description,
                head=branch_name,
                base=repo.default_branch
            )
            return pr.html_url
        except Exception as e:
            print(f"Error creating pull request: {str(e)}")
            return None

    def get_file_content(self, file_path, branch=None):
        """Get the content of a file from the repository."""
        try:
            repo = self._require_repo()
            ref = branch if branch is not None else GithubObject.NotSet
            contents = repo.get_contents(file_path, ref=ref)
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