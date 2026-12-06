# WRDS MCP Server

> Part of [Antigravity Academic Workflow Suite](../../README.md) (adapted from `Barrios88/barrios-skills`). **Full setup:** [wrds-mcp-setup.md](../../.agents/skills/wrds/references/wrds-mcp-setup.md) — includes your WRDS username/password and Duo tunnel workflow.


MCP (Model Context Protocol) server for [WRDS](https://wrds-www.wharton.upenn.edu/) — Wharton Research Data Services.

## Features

- **Schema exploration**: List libraries, tables, describe columns
- **SQL queries**: Run read-only SQL against WRDS
- **Data download**: Export to CSV, Parquet, or JSON
- **Smart tools**: Pre-built queries for CRSP returns, Compustat fundamentals, and CRSP-Compustat merges
- **SSH tunnel**: Bypasses WRDS MFA by tunneling through wrds-cloud

## Prerequisites

- WRDS account with active subscription
- `paramiko` installed (`pip install paramiko` for the Duo keyboard-interactive SSH tunnel; see `tunnel/tunnel_up.sh`)
- Python 3.10+

## Setup

```bash
# Install
pip install -e .

# Set credentials
export WRDS_USERNAME="your_username"
export WRDS_PASSWORD="your_password"

# Optional: set download directory (default: ~/wrds_data)
export WRDS_DOWNLOAD_DIR="/path/to/downloads"
```

## Usage with Google Antigravity

This repository bundles the WRDS MCP plugin at [`.agents/plugins/wrds-tools/mcp_config.json`](../../.agents/plugins/wrds-tools/mcp_config.json), which reads credentials from environment variables (`${env:WRDS_USERNAME}` and `${env:WRDS_PASSWORD}`) and connects via `WRDS_TUNNEL_PORT`:

```json
{
  "mcpServers": {
    "wrds": {
      "command": "python3",
      "args": ["-m", "wrds_mcp.server"],
      "env": {
        "PYTHONPATH": "${workspaceFolder}/mcp/wrds-mcp",
        "WRDS_USERNAME": "${env:WRDS_USERNAME}",
        "WRDS_PASSWORD": "${env:WRDS_PASSWORD}",
        "WRDS_TUNNEL_PORT": "49600"
      }
    }
  }
}
```

## Available Tools

| Tool | Description |
|------|-------------|
| `wrds_list_libraries` | List all WRDS database schemas |
| `wrds_list_tables` | List tables within a library |
| `wrds_describe_table` | Describe columns and row count |
| `wrds_sample_data` | Preview sample rows |
| `wrds_run_sql` | Execute read-only SQL queries |
| `wrds_download_data` | Download data to CSV/Parquet/JSON |
| `wrds_get_crsp_returns` | Fetch CRSP daily/monthly returns |
| `wrds_get_compustat` | Fetch Compustat annual/quarterly data |
| `wrds_merge_crsp_compustat` | Merge CRSP + Compustat via CCM |
