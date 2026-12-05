# AfriTech Connect Knowledge Assistant (prototype, fictional organisation)

All organisation data is fictional.

## What it does
Enquiry -> input validation -> retrieval of relevant knowledge-base sections (S7 contact and S5 hours always
included) -> quarantine of instruction-like reference text -> model call -> reply parsing -> automatic checks
(cited sections, numbers, emails, links, unsupported topics) -> answer, or fallback + human-review ticket.

## Implemented and tested (mock model)
Validation, retrieval, quarantine, reply parsing, verification, escalation rules, review queue, CLI prompt builder.

## NOT implemented
Django REST Framework API, React interface, PostgreSQL and embeddings, any web hosting, any real users.

## Run the tests (no installs needed)
    python -m unittest tests.test_components -v
    python run_scenarios.py my_run

## Manual workflow
    python cli.py prompt "How much does AI Foundations cost?"
Copy the printed prompt into a fresh chat with an AI model, then record the reply.

## Live use (optional)
    pip install anthropic
    export ANTHROPIC_API_KEY=...  
    export ANTHROPIC_MODEL=...   
    python cli.py ask "How do I apply?"
    python cli.py review           # list enquiries waiting for a person

## Layout
    data/knowledge_base.txt   fictional source, one section per line (S8 is a deliberately planted instruction)
    prompts/system_prompt.txt assistant rules; {context} receives the retrieved sections
    assistant/                kb, validate, retrieve, safety, model, verify, review_queue, pipeline
    scenarios.py              13 scenario tests; run_scenarios.py runs them
    results/                  recorded outputs (run1 = before fixes, run2 = after fixes)
