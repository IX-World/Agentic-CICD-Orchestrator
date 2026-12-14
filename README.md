# Agentic CI/CD Orchestrator · V2

[![Policy CI](https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/workflows/ci.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-126653)](LICENSE)
[![Python 3.11–3.14](https://img.shields.io/badge/Python-3.11–3.14-315C9B)](.github/workflows/ci.yml)

**[Explore the two runs](https://ix-world.github.io/Agentic-CICD-Orchestrator/)** · [Français](README.fr.md) · [Measured outputs](harness/reference.json) · [V1](V1.md)

**What happens when two LLM agents agree on the wrong evidence?** Both cited a data retention clause as support for a different contractual duty. Open **Droit → DPA-F** to see why the harness asks a lawyer to check the citation. Then inspect **DPA-G** to see where that same clause belongs.

V2 is a Python orchestration harness for two synthetic document reviews in France and the EU. The agents read numbered, post-OCR text. The demo replays actual CPU inference and can be opened offline. It has no upload function. Never use real patient records, client files or infrastructure inventories.

| Reviewer | Synthetic document | Question for the human |
| --- | --- | --- |
| Hospital physician | [Discharge letter](harness/cases/health.json) | A result is pending. Who will receive it and follow up? |
| Lawyer and privacy officer | [Health data processing agreement](harness/cases/law.json) | Do the terms about retention, deletion and processor assistance match the agreed obligations? |

## Where the harness intervenes

```mermaid
flowchart TD
    A[Approved synthetic text + mock inventory] --> B{Preflight}
    B -->|Outside boundary| S[Stop]
    B -->|Allowed| C[Reader · classify and locate lines]
    C --> D[Critic · challenge proposed citations]
    D --> E{Schema and type checks}
    E -->|Unknown or incorrect type| S
    E -->|Recognized| F[Reconcile citations with fixed business rules]
    F --> G[Human review with evidence and unresolved questions]
```

- **Infrastructure.** The [manifest](harness/environment.json) declares a simulated source, review boundary, storage and backup questions. The program validates the configuration before inference. It neither discovers systems nor certifies the environment.
- **Two LLM roles.** The [reader and critic](harness/llm.py) are separate, schema-constrained requests to the same local Qwen model. The critic sees the reader’s proposals. Their mistakes can be correlated.
- **Business rules.** A [deterministic layer](harness/review.py) checks citations against literal text markers. Incomplete evidence, contradictory terms and external checks stay visible. A recognized document always goes to a professional. There is no diagnosis, legal opinion, automatic clearance or write-back.

## Two live runs on exactly the same examples

| Run and document | Classification | Correct citations / proposed | Correct / expected | Input + output tokens | Inference |
| --- | --- | ---: | ---: | ---: | ---: |
| [01 · 1.7B](https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/runs/49277188674) · Health | Recognized | 6/7 | 6/6 | 1,125 + 192 | 37.33 s |
| 01 · Contract | **Blocked** | 6/9 | 6/8 | 1,406 + 226 | 45.55 s |
| [02 · 4B](https://github.com/IX-World/Agentic-CICD-Orchestrator/actions/runs/49319091303) · Health | Recognized | 6/6 | 6/6 | 1,658 + 188 | 61.15 s |
| 02 · Contract | Recognized | **8/9** | 8/8 | 2,047 + 226 | 64.38 s |

The first run failed because both agents classified the contract as a discharge letter. The second used a larger model and revised French instructions. Both variables changed. These two examples were used during development and cannot establish general accuracy. The measures count matching pairs of control ID and line ID before the business checks, even for a rejected classification.

The eight calls incurred **USD 0 in model API fees**. The workflow runs llama.cpp locally on a standard public GitHub Actions runner. Reported latencies exclude downloads and model loading. Supplying `--hourly-usd` estimates compute separately. Invalid responses, timeouts, disagreements, incorrect classes, false citations and missing evidence are tracked separately.

## Reproduce the checks

Python 3.11–3.14, standard library only for tests and replay.

```sh
git clone https://github.com/IX-World/Agentic-CICD-Orchestrator.git
cd Agentic-CICD-Orchestrator
python -m harness
python -m unittest discover -s tests -v
python -m harness.replay
```

The [CI workflow](.github/workflows/ci.yml) verifies both generations of the demo offline. Run the separate [manual CPU workflow](.github/workflows/harness.yml) for new inference. It verifies the engine and weight digests, binds the server to loopback and limits each document to two calls. For local setup, command examples and measurement definitions, see the [harness guide](HARNESS.md). The [French review guide](docs-cadre-fr.md) links to the source texts and explains what a professional must still verify.

## Earlier experiment

[V1](https://ix-world.github.io/Agentic-CICD-Orchestrator/v1.html) shows how deterministic agents can repair a text normalization policy. Both [original commands](V1.md) and tests remain available.

[MIT for project code](LICENSE) · Idriss Saadallah · The model and runtime retain their own licenses.
