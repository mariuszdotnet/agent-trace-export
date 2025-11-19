#!/usr/bin/env python3
import os, sys, csv, json, time
from typing import Dict
import requests
from azure.identity import DefaultAzureCredential

ENDPOINT    = os.getenv("AGENT_ENDPOINT", "https://mk-ai-foundry-instance.services.ai.azure.com/api/projects/AgentDemoProject")
API_VERSION = os.getenv("AGENT_API_VERSION", "v1")

SCOPE = "https://ai.azure.com/.default"
_token_cache = {"token": None, "expires": 0}
_credential = DefaultAzureCredential()

def acquire_token() -> str:
    """Return a bearer token using DefaultAzureCredential, cached until near expiry (5 min window)."""
    now = time.time()
    if _token_cache["token"] and (_token_cache["expires"] - now) > 300:
        return _token_cache["token"]
    t = _credential.get_token(SCOPE)
    _token_cache["token"] = t.token
    _token_cache["expires"] = t.expires_on
    return t.token

def auth_headers() -> Dict[str, str]:
    token = acquire_token()
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

if not ENDPOINT:
    sys.exit("Please set AGENT_ENDPOINT environment variable or modify ENDPOINT default.")

OUT_JSONL = "threads_export.jsonl"
OUT_CSV   = "threads_export.csv"

def get(url):
    r = requests.get(
        url,
        headers=auth_headers(),
        timeout=60
    )
    r.raise_for_status()
    return r.json()

def list_threads():
    threads = []
    after = None
    while True:
        q = f"limit=100&order=asc"
        if after:
            q += f"&after={after}"
        url = f"{ENDPOINT}/threads?api-version={API_VERSION}&{q}"
        data = get(url)
        threads.extend(data.get("data", []))
        if not data.get("has_more"):
            break
        # Some APIs return a pagination cursor; try last thread id if present.
        after = data.get("last_id") or (threads[-1]["id"] if threads else None)
    return threads

def get_thread(thread_id):
    return get(f"{ENDPOINT}/threads/{thread_id}?api-version={API_VERSION}")

def get_messages(thread_id):
    # If your messages collection paginates, you can add similar pagination here.
    return get(f"{ENDPOINT}/threads/{thread_id}/messages?api-version={API_VERSION}")

def flatten_messages(thread_id, messages_payload):
    rows = []
    items = messages_payload.get("data", []) if isinstance(messages_payload, dict) else []
    for m in items:
        msg_id = m.get("id")
        role = m.get("role") or m.get("author", {}).get("role")
        created = m.get("created_at")
        # Content may be structured; try to normalize to simple text where possible
        content = None
        if "content" in m:
            c = m["content"]
            if isinstance(c, list):
                # e.g. OpenAI-style content parts
                texts = []
                for part in c:
                    if isinstance(part, dict):
                        if part.get("type") == "text":
                            # Handle nested text structure (e.g., {"type": "text", "text": {"value": "..."}})
                            text_val = part.get("text")
                            if isinstance(text_val, dict):
                                texts.append(text_val.get("value", json.dumps(text_val)))
                            elif isinstance(text_val, str):
                                texts.append(text_val)
                        elif "value" in part:
                            texts.append(str(part["value"]))
                    elif isinstance(part, str):
                        texts.append(part)
                content = "\n".join(texts) if texts else json.dumps(c)
            elif isinstance(c, dict):
                content = c.get("text") or json.dumps(c)
            else:
                content = str(c)
        rows.append({
            "thread_id": thread_id,
            "message_id": msg_id,
            "role": role,
            "created_at": created,
            "content": content
        })
    return rows

def select_threads(threads):
    """Display threads and prompt user to select which to export."""
    if not threads:
        print("No threads found.")
        sys.exit(0)
    
    print(f"\nFound {len(threads)} threads:\n")
    print(f"{'#':<4} {'Thread ID':<35} {'Name/Metadata'}")
    print("-" * 80)
    
    for idx, t in enumerate(threads, 1):
        thread_id = t.get("id", "unknown")
        # Try to extract a meaningful name from metadata
        metadata = t.get("metadata", {}) or {}
        name = metadata.get("name") or metadata.get("title") or t.get("name") or "(no name)"
        print(f"{idx:<4} {thread_id:<35} {name}")
    
    print("\n" + "=" * 80)
    print("Options:")
    print("  - Enter 'all' to export all threads")
    print("  - Enter thread number(s) separated by commas (e.g., 1,3,5)")
    print("  - Enter 'q' to quit")
    print("=" * 80)
    
    while True:
        choice = input("\nYour selection: ").strip().lower()
        
        if choice == 'q':
            print("Exiting.")
            sys.exit(0)
        
        if choice == 'all':
            return threads
        
        # Parse comma-separated numbers
        try:
            indices = [int(x.strip()) for x in choice.split(",")]
            selected = []
            for idx in indices:
                if 1 <= idx <= len(threads):
                    selected.append(threads[idx - 1])
                else:
                    print(f"Warning: Thread #{idx} out of range (1-{len(threads)}), skipping.")
            
            if selected:
                return selected
            else:
                print("No valid threads selected. Try again.")
        except ValueError:
            print("Invalid input. Enter 'all', thread numbers, or 'q'.")

def export_threads(threads):
    """Export selected threads to JSONL and CSV."""
    print(f"\nExporting {len(threads)} thread(s)...")
    
    exported_count = 0
    failed_threads = []
    
    with open(OUT_JSONL, "w", encoding="utf-8") as jf, \
         open(OUT_CSV, "w", encoding="utf-8", newline="") as cf:
        csvw = csv.DictWriter(cf, fieldnames=["thread_id","message_id","role","created_at","content"])
        csvw.writeheader()

        for idx, t in enumerate(threads, 1):
            tid = t["id"]
            try:
                print(f"  [{idx}/{len(threads)}] Exporting {tid}...", end=" ")
                thread_obj = get_thread(tid)
                messages_obj = get_messages(tid)

                jf.write(json.dumps({"thread": thread_obj, "messages": messages_obj}, ensure_ascii=False) + "\n")

                # Optional: flatten to CSV for quick analysis
                rows = flatten_messages(tid, messages_obj)
                for r in rows:
                    csvw.writerow(r)
                
                exported_count += 1
                print("✓")
            except Exception as e:
                failed_threads.append((tid, str(e)))
                print(f"✗ Error: {e}")
                continue

    print(f"\n{'='*80}")
    print(f"Export complete!")
    print(f"  Successfully exported: {exported_count}/{len(threads)} threads")
    if failed_threads:
        print(f"  Failed: {len(failed_threads)} threads")
        for tid, err in failed_threads:
            print(f"    - {tid}: {err[:80]}")
    print(f"\nWrote: {OUT_JSONL} and {OUT_CSV}")
    print(f"{'='*80}")

def main():
    all_threads = list_threads()
    selected_threads = select_threads(all_threads)
    export_threads(selected_threads)

if __name__ == "__main__":
    main()