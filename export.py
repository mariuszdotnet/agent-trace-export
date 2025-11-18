import asyncio
from azure.ai.projects.aio import AIProjectClient
from azure.identity.aio import DefaultAzureCredential
from azure.core.exceptions import ResourceNotFoundError

# Replace with a valid thread id
THREAD_ID = "thread_TrKmjDb1fkUaowiAMQ6saR6k" 

# Replace with your Azure AI Project endpoint
AIPROJECT_ENDPOINT = "https://mk-ai-foundry-instance.services.ai.azure.com/api/projects/AgentDemoProject"  


async def main():
    # Use async context managers to ensure sessions are closed cleanly.
    async with DefaultAzureCredential() as credential:
        async with AIProjectClient(
            endpoint=AIPROJECT_ENDPOINT,
            credential=credential,
        ) as client:
            agents_client = client.agents

            try:
                # Attempt to stream messages for the provided thread id.
                # print("Fetching messages for thread id:", THREAD_ID)
                msgs = agents_client.messages.list(thread_id=THREAD_ID)
                async for msg in msgs:
                    print(msg)
            except ResourceNotFoundError as first_err:
                print(f"Thread '{THREAD_ID}' not found (404). Original error: {first_err}")
                print("Attempting to create a new thread...")
                try:
                    new_thread = await agents_client.threads.create()
                    print(f"Created new thread id: {new_thread.id}")
                    # Optionally fetch messages (likely empty) for the new thread.
                    msgs = agents_client.messages.list(thread_id=new_thread.id)
                    async for msg in msgs:
                        print(msg)
                except ResourceNotFoundError as second_err:
                    print("Failed to create a thread. This usually means your project name or endpoint configuration is incorrect, or the Agents feature isn't enabled in this Azure AI Project.")
                    print("Ensure you instantiated AIProjectClient with the correct 'project_name'. Example:\n  AIProjectClient(endpoint=..., credential=..., project_name='YOUR_PROJECT')")
                    print(f"Secondary 404 while creating thread: {second_err}")

if __name__ == "__main__":
    asyncio.run(main())