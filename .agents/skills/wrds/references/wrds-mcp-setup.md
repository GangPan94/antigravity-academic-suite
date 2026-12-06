# WRDS MCP quick reference

Server source & install details: [mcp/wrds-mcp/README.md](../../../../mcp/wrds-mcp/README.md)

## Your credentials (required)

```bash
export WRDS_USERNAME="your_wrds_username"   # from WRDS account registration
export WRDS_PASSWORD="your_wrds_password"   # never commit or share
```

## Session startup

```bash
bash mcp/wrds-mcp/tunnel/tunnel_up.sh   # approve Duo Push once
```

## Antigravity MCP config (.agents/plugins/wrds-tools/mcp_config.json)

The bundled project plugin (`.agents/plugins/wrds-tools/mcp_config.json`) already sets `PYTHONPATH`, `${env:WRDS_USERNAME}`, `${env:WRDS_PASSWORD}`, and `WRDS_TUNNEL_PORT=49600` to route queries through the persistent tunnel above (removing `WRDS_TUNNEL_PORT` falls back to an in-process SSH tunnel):

```json
{
  "WRDS_USERNAME": "${env:WRDS_USERNAME}",
  "WRDS_PASSWORD": "${env:WRDS_PASSWORD}",
  "WRDS_TUNNEL_PORT": "49600"
}
```

## Shutdown

```bash
bash mcp/wrds-mcp/tunnel/tunnel_down.sh
```
