# Agent Trace Export

Simple async script to list messages from an Azure AI Project Agent Thread using the `azure-ai-projects` and `azure-ai-agents` SDKs.

## Contents
- `export.py` – async SDK-based message listing for single thread
- `export-rest.py` – **interactive REST-based bulk thread export** with selection menu
- `get-token.py` – helper to manually generate auth tokens
- `requirements.txt` – pinned dependencies

## Prerequisites
1. Python 3.9+ (recommend 3.11+)
2. An Azure AI Project with Agents feature enabled.
3. Authentication via `DefaultAzureCredential` (one of):
   - Logged in locally with `az login`
   - Environment variables for a service principal:
     - `AZURE_CLIENT_ID`
     - `AZURE_TENANT_ID`
     - `AZURE_CLIENT_SECRET`
   - Managed identity (in Azure hosting environment)

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
If you need to (re)generate the requirements file:
```bash
source .venv/bin/activate
pip freeze > requirements.txt
```

## Configuration
Edit these constants in `export.py`:
- `THREAD_ID` – existing thread id if you have one (e.g. from previous runs)
- `AIPROJECT_ENDPOINT` – your project endpoint (full URL including `/api/projects/<ProjectName>`)

If the thread id does not exist, the script will attempt to create a new thread and print its id.

## Usage
The script provides an interactive thread selection menu:

```bash
source .venv/bin/activate
python export-rest.py
```

You'll see a list of all threads with their IDs and names. Choose:
- `all` - Export all threads
- `1,3,5` - Export specific threads by number (comma-separated)
- `q` - Quit without exporting

### Non-interactive (programmatic use)
For automation, pipe your selection:
```bash
echo "all" | python export-rest.py
echo "1,5,10" | python export-rest.py
```

Output files:
- `threads_export.jsonl` - Full thread and message objects (one per line)
- `threads_export.csv` - Flattened messages in tabular format

### Legacy: Direct output capture
To view raw messages in terminal:
```bash
python export.py
```

## Notes
- **Authentication**: Uses `DefaultAzureCredential` (requires `az login` or service principal env vars)
- **Token scope**: `https://ai.azure.com/.default` for Azure AI Foundry Agents
- Output is raw `repr` of message objects in `export.py`; structured JSON/CSV in `export-rest.py`
- Failed threads (e.g., 500 errors) are skipped with warnings; successful exports continue
- Handle additional filtering by modifying the loop over messages or threads
- For troubleshooting 401/404 errors, verify endpoint URL, project name, and RBAC permissions

## Next Steps (Optional)
- Parse message objects into structured JSON.
- Add CLI arguments for `--thread-id` and output file path.
- Implement retry/backoff for transient network errors.

## License
Not specified – add one if needed.
