"""
Audit Automation Workflow
Coordinates Analyst + Validator + Writer agents to process audit data.

Usage:
    python examples/audit_automation.py --input ./data/sample_audit.json
"""

import json
import argparse
import os
from dotenv import load_dotenv
import autogen

from agents.orchestrator import OrchestratorAgent
from agents.base_agent import BaseAgent, AgentResult

load_dotenv()

LLM_CONFIG = {
    "config_list": [{
        "model": "gpt-4o",
        "api_key": os.getenv("OPENAI_API_KEY"),
    }],
    "temperature": 0.1,
    "timeout": 120,
}


class AnalystAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Analyst",
            system_message="""You are a financial analyst. Extract key data points,
            identify anomalies, and flag items that exceed policy thresholds.
            Always return structured JSON output.""",
            llm_config=LLM_CONFIG,
        )

    def run(self, task: str, context: dict = None) -> AgentResult:
        pass


class ValidatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Validator",
            system_message="""You are a compliance validator. Check each flagged item
            against company policy rules. Classify as: VIOLATION, WARNING, or CLEAR.
            Cite the specific policy rule for each finding.""",
            llm_config=LLM_CONFIG,
        )

    def run(self, task: str, context: dict = None) -> AgentResult:
        pass


class WriterAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Writer",
            system_message="""You are a report writer. Take validated audit findings
            and produce a clear, professional audit report. Include: Executive Summary,
            Findings, Severity levels, and Recommended Actions.""",
            llm_config=LLM_CONFIG,
        )

    def run(self, task: str, context: dict = None) -> AgentResult:
        pass


def run_audit(input_file: str):
    with open(input_file) as f:
        audit_data = json.load(f)

    specialists = [AnalystAgent(), ValidatorAgent(), WriterAgent()]
    orchestrator = OrchestratorAgent(llm_config=LLM_CONFIG, specialist_agents=specialists)

    task = f"""
    Process this audit data and produce a compliance report.
    
    Steps:
    1. Analyst: Extract all line items, identify amounts > $3000, missing receipts, unapproved vendors
    2. Validator: Check each flag against company policy. Classify VIOLATION or WARNING
    3. Writer: Produce executive audit report with findings and recommendations
    
    Audit Data:
    {json.dumps(audit_data, indent=2)}
    """

    print(f"\n{'='*60}")
    print("AUDIT AUTOMATION WORKFLOW STARTING")
    print(f"{'='*60}\n")

    result = orchestrator.run(task)

    print(f"\n{'='*60}")
    print(f"WORKFLOW COMPLETE — {'SUCCESS' if result.success else 'FAILED'}")
    print(f"Duration: {result.duration_ms:.0f}ms")
    print(f"{'='*60}\n")

    if result.success:
        print("FINAL REPORT:")
        print(result.output)
    else:
        print(f"ERROR: {result.error}")

    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run audit automation workflow")
    parser.add_argument("--input", default="./data/sample_audit.json", help="Path to audit JSON file")
    args = parser.parse_args()
    run_audit(args.input)
