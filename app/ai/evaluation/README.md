# AI Evaluation

Evaluation system for the AI Customer Operations Platform.

All experiment results are stored in Langfuse.

## Structure

```text
evaluation/
├── datasets/
│   ├── retrieval_cases.json
│   ├── rag_cases.json
│   ├── agent_cases.json
│   ├── workflow_cases.json
│   └── challenge_cases.json
├── evaluators/
│   ├── semantic.py
│   └── judge.py
├── helpers/
│   ├── agent.py
│   └── fixtures.py
├── runners/
│   ├── cheap_suite.py
│   ├── rag_smoke_suite.py
│   ├── agent_smoke_suite.py
│   ├── workflow_smoke_suite.py
│   └── challenge_suite.py
└── seed_datasets.py