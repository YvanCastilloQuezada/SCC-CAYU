# Prompt Engineering Agent

This directory contains the dedicated prompt-authoring agent for the 23-component evaluation program.

## Install location

Canonical lab root: `/home/arki/AGENT-COMPONENTS-LAB`

Copy/checkout this repository directory under:
`/home/arki/AGENT-COMPONENTS-LAB/agents/prompt-engineering-agent/`

The agent profile is deliberately platform-neutral. It is registered inside AGENT-COMPONENTS-LAB; it is **not** silently registered as a production CAYU agent and it does not receive runtime tools or execution permissions. A CAYU adapter can be designed later if needed and must follow SCC governance.

## Files

- `AGENT.md`: role, workflow, constraints and quality gate.
- `PROMPT-TEMPLATE.md`: reusable prompt skeleton.
- `prompt-manifest.json`: registry of generated prompts and provenance.
- `generated/`: one prompt per component ID.
- `schemas/prompt-manifest.schema.json`: manifest contract.

## Usage contract

For a given component ID, the agent reads the inventory and methodology, resolves source identity, generates a prompt, quality-checks it and records provenance. It does not execute the generated prompt or evaluate the component.

Prompts with incomplete identity or source metadata remain DRAFT. They must not pretend a product-specific prompt is grounded when the upstream repository has not been verified.
