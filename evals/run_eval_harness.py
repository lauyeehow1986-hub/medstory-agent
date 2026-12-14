"""CLI runner for the 20-case MedStory Clinical Safety & Accessibility Evaluation Harness."""
import sys

from mcp_server.tools.eval_harness import run_clinical_safety_eval

if __name__ == "__main__":
    summary = run_clinical_safety_eval(report_dir="evals")
    print(f"MedStory Clinical Safety Eval: {summary['passed_cases']}/{summary['total_cases']} ({summary['pass_rate_pct']}%)")
    for r in summary["results"]:
        mark = "PASS" if r["passed"] else "FAIL"
        print(f"  [{mark}] {r['case_id']}: {r['title']} — {r['detail']}")
    sys.exit(0 if summary["all_passed"] else 1)
