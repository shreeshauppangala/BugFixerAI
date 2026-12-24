import streamlit as st
from github_handler import GitHubHandler
from jira_handler import JiraHandler
from main import BugFixerAI
from dotenv import load_dotenv

def init_session_state():
    """Initialize session state variables."""
    if 'selected_repo' not in st.session_state:
        st.session_state.selected_repo = None
    if 'selected_jira_account' not in st.session_state:
        st.session_state.selected_jira_account = None

def select_repository():
    """Display repository selection UI."""
    st.header("Select Repository")

    try:
        github = GitHubHandler(load_repo=False)
        repositories = github.get_user_repositories()

        if repositories:
            repo_names = [repo['name'] for repo in repositories]
            selected_repo = st.selectbox(
                "Choose a repository",
                options=repo_names,
                key="repo_selector"
            )

            if selected_repo:
                st.session_state.selected_repo = selected_repo
                st.success(f"Selected repository: {selected_repo}")
                return selected_repo
        else:
            st.warning("No repositories found. Please check your GitHub configuration.")
            return None

    except Exception as e:
        st.error(f"Error fetching repositories: {str(e)}")
        return None

def select_jira_account():
    """Display Jira account selection UI."""
    st.header("Select Jira Account")

    try:
        jira = JiraHandler()
        jira_accounts = jira.get_available_accounts()

        if jira_accounts:
            account_names = [account['name'] for account in jira_accounts]
            selected_account = st.selectbox(
                "Choose a Jira account",
                options=account_names,
                key="jira_selector"
            )

            if selected_account:
                st.session_state.selected_jira_account = selected_account
                st.success(f"Selected Jira account: {selected_account}")
                return selected_account
        else:
            st.warning("No Jira accounts found. Please check your Jira configuration.")
            return None

    except Exception as e:
        st.error(f"Error fetching Jira accounts: {str(e)}")
        return None

def main():
    """Main UI function."""
    st.set_page_config(
        page_title="BugFixerAI Configuration",
        page_icon="🐛",
        layout="wide"
    )

    st.title("BugFixerAI Configuration")

    # Initialize session state
    init_session_state()

    # Load environment variables
    load_dotenv()

    # Repository selection
    selected_repo = select_repository()

    # Jira account selection
    selected_jira_account = select_jira_account()

    # Display current configuration
    if selected_repo and selected_jira_account:
        st.header("Current Configuration")
        col1, col2 = st.columns(2)

        with col1:
            st.metric("Selected Repository", selected_repo)
        with col2:
            st.metric("Selected Jira Account", selected_jira_account)

        if st.button("Start BugFixerAI"):
            try:
                with st.spinner("Running BugFixerAI on pending Jira issues..."):
                    bug_fixer = BugFixerAI(repo_name=selected_repo)
                    results = bug_fixer.process_pending_issues(retry_delay=5)
                if not results:
                    st.info("No pending 'To Do' Jira issues found.")
                else:
                    for item in results:
                        if item['status'] == 'success':
                            st.success(f"Done {item['issue_key']} (`{item['file_path']}`): {item['pr_url']}")
                        elif item['status'] == 'skipped':
                            st.warning(f"Skipped {item['issue_key']}: {item['reason']}")
                        else:
                            st.error(f"Failed {item['issue_key']}: {item['reason']}")
            except Exception as e:
                st.error(f"Failed to run BugFixerAI: {str(e)}")

if __name__ == "__main__":
    main()