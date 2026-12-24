import streamlit as st
from github_handler import GitHubHandler
from jira_handler import JiraHandler
from main import BugFixerAI
from dotenv import load_dotenv

def init_session_state():
    """Initialize session state variables."""
    if 'messages' not in st.session_state:
        st.session_state.messages = []
    if 'selected_repo' not in st.session_state:
        st.session_state.selected_repo = None
    if 'selected_jira_account' not in st.session_state:
        st.session_state.selected_jira_account = None
    if 'setup_complete' not in st.session_state:
        st.session_state.setup_complete = False

def add_message(role, content):
    """Append and render a chat message."""
    st.session_state.messages.append({"role": role, "content": content})
    st.chat_message(role).write(content)

def display_welcome_message():
    """Display the welcome message."""
    welcome_message = """
    👋 Welcome to BugFixerAI Chat!

    I'm your AI assistant that helps you fix bugs by connecting your GitHub repositories with Jira issues.

    Let's get started by setting up your configuration. I'll guide you through the process step by step.

    First, let's select your GitHub repository.
    """
    add_message("assistant", welcome_message)

def select_repository():
    """Display repository selection UI."""
    try:
        github = GitHubHandler(load_repo=False)
        repositories = github.get_user_repositories()

        if repositories:
            repo_names = [repo['name'] for repo in repositories]
            chosen_repo = st.selectbox(
                "Choose a repository",
                options=repo_names,
                key="repo_selector"
            )

            if st.button("Confirm Repository") and chosen_repo:
                st.session_state.selected_repo = chosen_repo
                add_message("assistant", f"✅ Selected repository: {chosen_repo}")
                st.rerun()
        else:
            st.warning("⚠️ No repositories found. Please check your GitHub configuration.")

    except Exception as e:
        st.error(f"❌ Error fetching repositories: {str(e)}")

def select_jira_account():
    """Display Jira account selection UI."""
    try:
        jira = JiraHandler()
        jira_accounts = jira.get_available_accounts()

        if jira_accounts:
            account_names = [account['name'] for account in jira_accounts]
            chosen_account = st.selectbox(
                "Choose a Jira account",
                options=account_names,
                key="jira_selector"
            )

            if st.button("Confirm Jira Account") and chosen_account:
                st.session_state.selected_jira_account = chosen_account
                add_message("assistant", f"✅ Selected Jira account: {chosen_account}")
                st.rerun()
        else:
            st.warning("⚠️ No Jira accounts found. Please check your Jira configuration.")

    except Exception as e:
        st.error(f"❌ Error fetching Jira accounts: {str(e)}")

def display_current_configuration():
    """Display current configuration summary."""
    if st.session_state.selected_repo and st.session_state.selected_jira_account:
        config_message = (
            "📋 Current Configuration:\n\n"
            f"Repository: {st.session_state.selected_repo}\n"
            f"Jira Account: {st.session_state.selected_jira_account}\n\n"
            "You're all set! Type **start** to process pending 'To Do' Jira issues."
        )
        add_message("assistant", config_message)
        st.session_state.setup_complete = True

def handle_user_input():
    """Handle user input in the chat interface."""
    if prompt := st.chat_input("Type your message here..."):
        add_message("user", prompt)

        if "start" in prompt.lower() and st.session_state.setup_complete:
            add_message("assistant", "🚀 Starting BugFixerAI with your configuration...")
            try:
                with st.spinner("Processing pending Jira issues..."):
                    bug_fixer = BugFixerAI(repo_name=st.session_state.selected_repo)
                    results = bug_fixer.process_pending_issues(retry_delay=5)
                if not results:
                    add_message("assistant", "ℹ️ No pending 'To Do' Jira issues found.")
                else:
                    lines = []
                    for item in results:
                        if item['status'] == 'success':
                            lines.append(f"✅ {item['issue_key']} (`{item['file_path']}`): {item['pr_url']}")
                        elif item['status'] == 'skipped':
                            lines.append(f"⏭️ {item['issue_key']} (skipped): {item['reason']}")
                        else:
                            lines.append(f"❌ {item['issue_key']}: {item['reason']}")
                    add_message("assistant", "\n".join(lines))
            except Exception as e:
                add_message("assistant", f"❌ Failed to run BugFixerAI: {str(e)}")
        elif "help" in prompt.lower():
            help_message = """
            🤖 BugFixerAI Help:

            1. Select and confirm your GitHub repository
            2. Select and confirm your Jira account
            3. Once configured, type 'start' to begin fixing bugs

            Need more help? Just ask!
            """
            add_message("assistant", help_message)
        else:
            response_message = "I'm here to help you set up and use BugFixerAI. Type 'help' for instructions or 'start' to begin once configured."
            add_message("assistant", response_message)

def main():
    """Main chat interface function."""
    st.set_page_config(
        page_title="BugFixerAI Chat",
        page_icon="🐛",
        layout="wide"
    )

    st.title("BugFixerAI Chat")

    init_session_state()
    load_dotenv()

    if not st.session_state.messages:
        display_welcome_message()
    else:
        for message in st.session_state.messages:
            st.chat_message(message["role"]).write(message["content"])

    if not st.session_state.selected_repo:
        select_repository()
    elif not st.session_state.selected_jira_account:
        select_jira_account()
    elif not st.session_state.setup_complete:
        display_current_configuration()

    handle_user_input()

if __name__ == "__main__":
    main()