# Agentic CI/CD Orchestrator

[![Policy CI](https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/workflows/ci.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-126653)](LICENSE)
[![Python 3.11–3.14](https://img.shields.io/badge/Python-3.11–3.14-315C9B)](.github/workflows/ci.yml)

**[Explore three runs in your browser](https://ix-world.github.io/Agentic-CICD-Orchestrator/)** · [Français](README.fr.md) · [Inspect the checks](orchestrator/agents.py)

A change meant to tidy whitespace turns **Café noir** into **Cafe noir**. Can a CI pipeline identify the offending step, propose a smaller policy and recognize when the requirements themselves conflict?

This Python demo gives three local agents a shared proposal and separate responsibilities. An edit planner uses their feedback to revise the proposal. Each agent is a deterministic function. Everything runs on synthetic data with the standard library, zero model calls and no API keys.

| Replay | Initial examples | Final examples | Decision |
| --- | ---: | ---: | --- |
| [Repair](examples/repair.json) | 2/4 | 4/4 | Remove `strip_accents` and request human review |
| [Clean](examples/clean.json) | 4/4 | 4/4 | Request review on the first attempt |
| [Blocked](examples/blocked.json) | 2/3 | 2/3 | Stop. Preserving case conflicts with the expected lowercase output |

## Run it locally

Use Python 3.11–3.14 from the repository root. No installation step is required.

```sh
git clone https://github.com/IX-World/Agentic-CICD-Orchestrator.git
cd Agentic-CICD-Orchestrator
python -m orchestrator examples/repair.json
python -m orchestrator examples/clean.json --json
python -m unittest discover -s tests -v
```

Try `python -m orchestrator examples/repair.json --budget 1` to see the same proposal stop before it can repair the error. The default budget is two attempts.

| Exit | Meaning |
| ---: | --- |
| 0 | All checks pass. A human must still decide whether to adopt the proposed policy. |
| 1 | No improving edit is available or the attempt limit was reached. |
| 2 | Invalid input or arguments. |

## How a decision is made

```mermaid
flowchart TD
    A[JSON contract] --> B[Proposed policy]
    B --> T[Tests]
    B --> Q[Quality]
    B --> D[Documentation]
    T --> J{Collect findings}
    Q --> J
    D --> J
    J -->|All pass| H[Human review]
    J -->|Failures| P{Improving edit within budget?}
    P -->|Yes| B
    P -->|No| S[Stop and explain]
```

1. **Tests** compare each transformed string with its expected output.
2. **Quality** checks explicit preservation rules and verifies that a second pass leaves each sample unchanged.
3. **Documentation** checks that every operation appears in the contract's documented list.

The [orchestrator](orchestrator/engine.py) runs these checks concurrently on the same immutable proposal. If a check fails, the [planner](orchestrator/agents.py) considers removing one step, inserting one documented operation or swapping two neighbors. It minimizes quality and documentation findings first, then example failures. Only a strictly better candidate gets another attempt, with ties resolved in planning order.

The planner cannot change the examples or relax a requirement. A local search may miss a solution that needs several simultaneous edits. Passing a small fixture says nothing about accuracy on unseen text. A maintainer still needs to read the trace and review any real change separately. The demo has no merge, approval or deployment capability.

## Try a different contract

Copy [repair.json](examples/repair.json) and change only the proposed policy or expected examples. The goal is a human-readable description. Agents evaluate structured fields.

| Field | Accepted data |
| --- | --- |
| `scenario`, `goal` | Nonblank names and descriptions of up to 40 and 240 characters respectively |
| `policy` | Ordered, unique operations. An empty list leaves text unchanged. |
| `documented` | Operations available to the planner, also checked by the documentation agent |
| `preserve` | Any subset of `case` and `accents` |
| `examples` | 1–64 pairs of input and expected strings, each up to 256 characters |

The [loader](orchestrator/contract.py) accepts UTF-8 JSON files up to 64 KiB. Available transforms are NFC composition (`nfc`), whitespace trimming and collapsing (`collapse_spaces`), Unicode case folding (`casefold`) and removing nonspacing marks after decomposition (`strip_accents`). Removing marks can change meaning across scripts. Use synthetic text because findings can include expected and actual output.

## Reproduce the report

[GitHub Actions](.github/workflows/ci.yml) runs the tests on Python 3.11–3.14 and writes an attempt count, initial and final test results, decision and elapsed time to each job summary. The deliberately blocked example must remain blocked for CI to pass. Timing depends on the runner and is excluded from the replay.

- `python -m orchestrator.demo` checks the [offline viewer](docs/index.html) against fresh results.
- `python -m orchestrator.demo --write` replaces its embedded JSON after an intentional change. Review the diff before committing.
- Open `docs/index.html` locally to inspect every attempt without a server or a network connection.

## Contributing

For a new behavior, include a synthetic case, explain the decision you expect and add a regression test. Keep the fixture small enough for a reviewer to reason through by hand.

[MIT](LICENSE) · Idriss Saadallah
