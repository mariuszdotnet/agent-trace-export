# Agent Trace Export

Simple async script to list messages from an Azure AI Project Agent Thread using the `azure-ai-projects` and `azure-ai-agents` SDKs.

## Contents
- `export.py` – streams all messages for a given thread id (or creates a new thread if not found)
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
Run the export and capture output:
```bash
source .venv/bin/activate
python export.py > thread-log.json
```
Contents of `thread-log.json` will be the textual representation of each message object printed line by line.

To simply view messages in the terminal:
```bash
python export.py
```

## Notes
- Output is raw `repr` of message objects; adapt parsing as needed.
- Handle additional filtering by modifying the loop over `msgs`.
- For troubleshooting 404 errors, verify the `project_name` portion of your endpoint and that Agents feature is enabled.

## Next Steps (Optional)
- Parse message objects into structured JSON.
- Add CLI arguments for `--thread-id` and output file path.
- Implement retry/backoff for transient network errors.

## License
Not specified – add one if needed.
