# Workspace inventory (merged from former workspace-inventory skill)

Discover directory layouts, product boundaries, and local tools across the target workspace in a privacy-preserving manner.

## Core Rules
1. **Metadata Only**: Report directory paths, counts, and file names. Do not dump file contents, especially in `01_Brain/finance`, `01_Brain/health`, or credentials.
2. **Product Boundaries**: Treat each `03_Product/<name>` as an independent project with its own Git tree.
3. **Execution**:
   ```bash
   python .agents/tools/workspace_inventory.py --root <root> --json
   ```

## Workflow
1. Run the inventory tool with `--root <root> --json`.
2. Inspect the JSON output to identify available directories, active roles, and available tools.
3. Present findings clearly to the user with relative paths and brief descriptions.
