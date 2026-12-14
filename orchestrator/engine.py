"""Run a bounded feedback loop. Only a human can accept a proposal."""

from concurrent.futures import ThreadPoolExecutor

from .agents import REVIEWERS, propose
from .contract import Task


def run(task: Task, budget: int = 2) -> dict:
    if type(budget) is not int or not 1 <= budget <= 5:
        raise ValueError("budget must be an integer from 1 to 5")
    attempts = []
    policy = task.policy
    with ThreadPoolExecutor(max_workers=len(REVIEWERS)) as pool:
        for number in range(1, budget + 1):
            # All three reviewers see the same immutable proposal.
            futures = [pool.submit(agent, task, policy) for agent in REVIEWERS]
            checks = tuple(future.result() for future in futures)
            next_policy = None
            if all(check.passed for check in checks):
                decision = "review_required"
                reason = "All checks passed. A human must decide whether to adopt the policy."
            elif number == budget:
                decision, reason = "blocked", "Attempt budget exhausted. Review the failing checks."
            elif edit := propose(task, policy, checks):
                next_policy, reason = edit
                decision = "revise"
            else:
                decision, reason = "blocked", "No single edit improves the result. Review the contract."

            attempts.append({
                "number": number,
                "policy": list(policy),
                "checks": [check.report() for check in checks],
                "decision": decision,
                "reason": reason,
            })
            if next_policy is None:
                break
            policy = next_policy

    return {
        "scenario": task.scenario,
        "goal": task.goal,
        "state": attempts[-1]["decision"],
        "budget": budget,
        "attempts": attempts,
    }
