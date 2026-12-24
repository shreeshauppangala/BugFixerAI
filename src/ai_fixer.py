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

    def _generate(self, system_instruction, prompt):
        """Send a prompt to Gemini with a system instruction and return text."""
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
            ),
        )
        return response.text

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

    def generate_code_fix(self, code_snippet, issue_description):
        """Generate updated file contents fixing the issue (code only, no prose)."""
        prompt = f"""
        Fix the following code based on the issue description:

        Issue: {issue_description}

        Current code:
        {code_snippet}

        Return ONLY the complete updated file contents, with no explanations,
        commentary, or text outside the code.
        """

        raw = self._generate(
            "You are an expert software developer. Output only the complete fixed source code without prose or explanations.",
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