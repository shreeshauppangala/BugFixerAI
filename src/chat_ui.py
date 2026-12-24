import streamlit as st
from github_handler import GitHubHandler
from jira_handler import JiraHandler
import os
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

def display_welcome_message():
    """Display the welcome message."""
    welcome_message = """
    👋 Welcome to BugFixerAI Chat!

    I'm your AI assistant that helps you fix bugs by connecting your GitHub repositories with Jira issues.

    Let's get started by setting up your configuration. I'll guide you through the process step by step.

    First, let's select your GitHub repository.
    """
    st.session_state.messages.append({"role": "assistant", "content": welcome_message})
    st.chat_message("assistant").write(welcome_message)

def select_repository():
    """Display repository selection UI."""
    try:
        github = GitHubHandler()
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
                success_message = f"✅ Selected repository: {selected_repo}"
                st.session_state.messages.append({"role": "assistant", "content": success_message})
                st.chat_message("assistant").write(success_message)
                return selected_repo
        else:
            warning_message = "⚠️ No repositories found. Please check your GitHub configuration."
            st.session_state.messages.append({"role": "assistant", "content": warning_message})
            st.chat_message("assistant").write(warning_message)
            return None

    except Exception as e:
        error_message = f"❌ Error fetching repositories: {str(e)}"
        st.session_state.messages.append({"role": "assistant", "content": error_message})
        st.chat_message("assistant").write(error_message)
        return None

def select_jira_account():
    """Display Jira account selection UI."""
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
                success_message = f"✅ Selected Jira account: {selected_account}"
                st.session_state.messages.append({"role": "assistant", "content": success_message})
                st.chat_message("assistant").write(success_message)
                return selected_account
        else:
            warning_message = "⚠️ No Jira accounts found. Please check your Jira configuration."
            st.session_state.messages.append({"role": "assistant", "content": warning_message})
            st.chat_message("assistant").write(warning_message)
            return None

    except Exception as e:
        error_message = f"❌ Error fetching Jira accounts: {str(e)}"
        st.session_state.messages.append({"role": "assistant", "content": error_message})
        st.chat_message("assistant").write(error_message)
        return None

def display_current_configuration():
    """Display current configuration summary."""
    if st.session_state.selected_repo and st.session_state.selected_jira_account:
        config_message = """
        📋 Current Configuration:

        Repository: {repo}
        Jira Account: {jira}

        You're all set! You can now start using BugFixerAI to fix bugs.
        """.format(
            repo=st.session_state.selected_repo,
            jira=st.session_state.selected_jira_account
        )
        st.session_state.messages.append({"role": "assistant", "content": config_message})
        st.chat_message("assistant").write(config_message)
        st.session_state.setup_complete = True

def handle_user_input():
    """Handle user input in the chat interface."""
    if prompt := st.chat_input("Type your message here..."):
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})
        st.chat_message("user").write(prompt)

        # Process user input
        if "start" in prompt.lower() and st.session_state.setup_complete:
            start_message = "🚀 Starting BugFixerAI with your configuration..."
            st.session_state.messages.append({"role": "assistant", "content": start_message})
            st.chat_message("assistant").write(start_message)
            # Here you would start the main BugFixerAI process
        elif "help" in prompt.lower():
            help_message = """
            🤖 BugFixerAI Help:

            1. Select your GitHub repository
            2. Select your Jira account
            3. Once configured, type 'start' to begin fixing bugs

            Need more help? Just ask!
            """
            st.session_state.messages.append({"role": "assistant", "content": help_message})
            st.chat_message("assistant").write(help_message)
        else:
            response_message = "I'm here to help you set up and use BugFixerAI. Type 'help' for instructions or 'start' to begin once configured."
            st.session_state.messages.append({"role": "assistant", "content": response_message})
            st.chat_message("assistant").write(response_message)

def main():
    """Main chat interface function."""
    st.set_page_config(
        page_title="BugFixerAI Chat",
        page_icon="🐛",
        layout="wide"
    )

    st.title("BugFixerAI Chat")

    # Initialize session state
    init_session_state()

    # Load environment variables
    load_dotenv()

    # Display welcome message if no messages exist
    if not st.session_state.messages:
        display_welcome_message()

    # Display chat history
    for message in st.session_state.messages:
        st.chat_message(message["role"]).write(message["content"])

    # Handle repository selection
    if not st.session_state.selected_repo:
        select_repository()

    # Handle Jira account selection
    if st.session_state.selected_repo and not st.session_state.selected_jira_account:
        select_jira_account()

    # Display current configuration
    if st.session_state.selected_repo and st.session_state.selected_jira_account and not st.session_state.setup_complete:
        display_current_configuration()

    # Handle user input
    handle_user_input()

if __name__ == "__main__":
    main()