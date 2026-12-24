# Scripts

Helper scripts for development, testing and the Raspberry Pi. The PowerShell scripts target Windows development machines.

| Script | Where | What it does |
|---|---|---|
| `dev.ps1` | laptop | Starts the API with auto-reload (token `dev-token` unless `HEALTH_API_TOKEN` is set; multi-turn chat unless `CHAT_MULTI_TURN=0` is set) |
| `test.ps1` | laptop | Runs the Python tests and the dashboard contract tests |
| `build_dashboard.ps1` | laptop | Builds `dashboard/dist` (needs Node.js 20 or newer) |
| `fetch_chat_model.ps1` | laptop | Downloads the Qwen3.5-0.8B student GGUF into `slm/models/` and checks its SHA-256 |
| `status_pi.sh` | Pi | Startup health check of services, ports and models; run with `sudo /opt/health/scripts/status_pi.sh` |

Linux and macOS equivalents of the laptop scripts are the commands listed in [`../README.md`](../README.md) and [`../app/README.md`](../app/README.md).
