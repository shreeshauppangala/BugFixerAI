import json
import re
from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GEMINI_MODEL

class AIFixer:
    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)
        self.model = GEMINI_MODEL

    @staticmethod
    def _extract_code(response_text):
        """Extract raw code if the model wraps it in a markdown code block."""
        text = (response_text or '').strip()
        fenced = re.fullmatch(r'```[^\n]*\n(.*?)\n?```', text, re.DOTALL)
        if fenced:
            return fenced.group(1)
        blocks = re.findall(r'```[^\n]*\n(.*?)\n?```', text, re.DOTALL)
        if len(blocks) == 1:
            return blocks[0]
        return text

    def _generate(self, system_instruction, prompt, response_mime_type=None):
        """Send a prompt to Gemini with a system instruction and return text."""
        cfg_kwargs = {"system_instruction": system_instruction}
        if response_mime_type:
            cfg_kwargs["response_mime_type"] = response_mime_type
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(**cfg_kwargs),
        )
        return response.text

    def identify_target_file(self, issue_summary, issue_description, issue_type, file_tree):
        """Automatically pick the file to modify/create (or skip) for a Jira ticket."""
        files_block = "\n".join(file_tree) if file_tree else "(repository is currently empty)"
        prompt = f"""
        Given this Jira ticket and the repository file list, decide the single best action.

        Ticket Type: {issue_type}
        Summary: {issue_summary}
        Description:
        {issue_description or "(no description provided)"}

        Repository files:
        {files_block}

        Return a JSON object with exactly these keys:
        - "action": one of "modify", "create", or "skip"
          * "modify": the ticket clearly maps to an existing file in the repository list
          * "create": the ticket asks to add a new file/feature/task/test that does not exist yet
          * "skip": the ticket is non-code (e.g. Jira onboarding checklist, meeting, admin task)
                    OR is far too vague to safely make a real code change
        - "file_path": relative POSIX path (e.g. "src/app.py"), or null if action is "skip"
        - "reason": concise one-sentence explanation of the decision
        """

        raw = self._generate(
            "You are a senior software engineer triaging Jira tickets against a GitHub repository. Always respond with valid JSON only.",
            prompt,
            response_mime_type="application/json",
        )
        cleaned = self._extract_code(raw)
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ValueError(f"AI returned invalid JSON during file discovery: {e}")

        action = str(data.get("action", "skip")).strip().lower()
        if action not in ("modify", "create", "skip"):
            action = "skip"
        file_path = data.get("file_path")
        if isinstance(file_path, str):
            file_path = file_path.strip().lstrip('./') or None
        else:
            file_path = None
        if action != "skip" and not file_path:
            action = "skip"

        return {
            "action": action,
            "file_path": file_path,
            "reason": str(data.get("reason") or "").strip(),
        }

    def analyze_issue(self, issue_description):
        """Analyze the issue description and generate a solution."""
        prompt = f"""
        Analyze the following issue and provide a solution:

        {issue_description}

        Please provide:
        1. The root cause of the issue
        2. The proposed solution
        3. Any potential risks or considerations
        """

        return self._generate(
            "You are an expert software developer who analyzes issues and provides solutions.",
            prompt,
        )

    def generate_code_fix(self, code_snippet, issue_description, file_path=None):
        """Generate updated or new file contents addressing the issue (code only, no prose)."""
        if code_snippet is None:
            prompt = f"""
        Create the new file `{file_path or 'target file'}` to implement the following Jira ticket:

        Ticket: {issue_description}

        Return ONLY the complete file contents, with no explanations,
        commentary, or text outside the code.
        """
        else:
            prompt = f"""
        Update the following file `{file_path or 'target file'}` to address the Jira ticket:

        Ticket: {issue_description}

        Current code:
        {code_snippet}

        Return ONLY the complete updated file contents, with no explanations,
        commentary, or text outside the code.
        """

        raw = self._generate(
            "You are an expert software developer. Output only the complete source code without prose or explanations.",
            prompt,
        )
        return self._extract_code(raw)

    def validate_solution(self, code_snippet, issue_description):
        """Validate if the proposed solution addresses the issue."""
        prompt = f"""
        Validate if the following code fixes the issue:

        Issue: {issue_description}

        Proposed solution:
        {code_snippet}

        Please provide:
        1. Whether the solution addresses the root cause
        2. Any potential edge cases or issues
        3. Suggestions for improvement
        """

        return self._generate(
            "You are an expert software developer who validates code solutions.",
            prompt,
        )

    def generate_pull_request_description(self, issue_key, issue_summary, changes_made):
        """Generate a pull request description based on the changes made."""
        prompt = f"""
        Generate a pull request description for these changes:

        Issue: {issue_key}
        Summary: {issue_summary}

        Changes Made:
        {changes_made}

        Please provide:
        1. A clear description of the changes
        2. The impact of these changes
        3. Testing instructions
        """

        try:
            return self._generate(
                "You are an expert software developer who generates pull request descriptions.",
                prompt,
            )
        except Exception as e:
            raise Exception(f"Failed to generate PR description: {str(e)}")