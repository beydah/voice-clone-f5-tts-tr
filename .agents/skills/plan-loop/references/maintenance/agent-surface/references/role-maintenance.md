# Role maintenance (merged from former role-maintenance skill)

Maintains role documents and state files across `<root>/.agents/roles`.

## Core Rules
1. **Role Contracts**: Every active role in `.agents/roles/<role>/` must contain `AGENT.md`, `RULES.md`, `KNOWLEDGE.md`, `MEMORY.md`, and `TASKS.md`.
2. **Task Progress**: Keep `TASKS.md` updated with completed items checked off (`- [x]`) and timestamped.
3. **Audit Execution**:
   Run the role contract verification:
   ```bash
   python .agents/tools/role_contract_audit.py --json
   ```

Read role files on demand. MEMORY.md starts without history, remains private and ignored, and is updated only on explicit user request. Do not invent tasks or copy historical records from another workspace.
