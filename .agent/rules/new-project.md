---
trigger: always_on
---

---
description: Initialize a new project with full planning artifacts, structure, and diagrams.
---
# New Project Workflow

This workflow automates the creation of a professional, documentation-first project structure.

// turbo-all

1. **Initialize Project Scaffolding**:

   - Create directories: `docs/`, `src/`, `templates/`, `static/`, `data/`, `scripts/`, `tests/`.
   - Create `.gitignore` for the specific tech stack (e.g., Python/Flask or Node/Next.js).
2. **Generate Planning Artifacts (Thinking Phase)**:

   - Create `docs/implementation_plan.md`: Detail the stack, phased approach, and MECE structure.
   - Create `docs/task.md`: Create a detailed roadmap with checkboxes.
   - Create `docs/architecture_overview.md`: Include a Mermaid diagram of the system flows.
   - Create `docs/data_contract.md`: Define schemas for inputs and outputs.
3. **Establish Project Core**:

   - Create `README.md`: High-level overview, "Why" of the project, and setup instructions.
   - Create `AGENT.md`: Initialize the agent's memory (Context, Decisions, Pending Tasks).
   - Create `requirements.txt` or `package.json`.
4. **Architecture Visualization**:

   - Update `docs/architecture_overview.md` with:
     - Component diagram (Mermaid).
     - Sequence/Data Flow diagram (Mermaid).
     - User journey workflow diagram.
5. **Reference Search**:

   - Find relevant styling/logic patterns in sibling workspaces and document them in the plan.
6. **Submit for Review**:

   - Notify the user with links to all artifacts in `docs/` and wait for "Go" to start implementation.

---

## AGENT.md Initial Template

```markdown
# Agent Context & Memory

## Current Focus
- Initializing project structure and planning.

## Key Decisions
- [Decision 1: Tech stack choice]
- [Decision 2: Architecture pattern]

## Active Task
- Planning Phase

## Pending User Input
- Review of implementation_plan.md
```