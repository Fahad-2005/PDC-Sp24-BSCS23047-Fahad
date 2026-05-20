import httpx
import asyncio

BASE_URL = "http://127.0.0.1:8000"

async def simulate_race_condition(endpoint_type: str):
    """
    Simulates User A and User B pulling the document at 'version 1',
    then both trying to save different changes at the same time.
    """
    async with httpx.AsyncClient() as client:
        # Step 1: Both users read the current state of the document (Version 1)
        resp = await client.get(f"{BASE_URL}/documents/1")
        doc_data = resp.json()
        current_version = doc_data["version"]
        
        print(f"\n--- Testing {endpoint_type.upper()} Endpoint ---")
        print(f"Both users fetched Document. Current Version in DB: {current_version}")

       
        if endpoint_type == "naive":
            payload_a = {"content": "Alice's Changes"}
            payload_b = {"content": "Bob's Changes"}
            url = f"{BASE_URL}/documents/1/naive"
        else:
            payload_a = {"content": "Alice's Changes", "version": current_version}
            payload_b = {"content": "Bob's Changes", "version": current_version}
            url = f"{BASE_URL}/documents/1/secure"

        # Step 4: Send both update requests concurrently (at the exact same time)
        print("Sending both updates simultaneously...")
        response_a, response_b = await asyncio.gather(
            client.put(url, json=payload_a),
            client.put(url, json=payload_b)
        )

        print(f"User A response: {response_a.status_code} -> {response_a.json().get('message') or response_a.json().get('error')}")
        print(f"User B response: {response_b.status_code} -> {response_b.json().get('message') or response_b.json().get('error')}")
        
        # Step 5: Check what the database actually saved at the end
        final_resp = await client.get(f"{BASE_URL}/documents/1")
        print(f"Final Data stored in Database: {final_resp.json()}")

async def main():
    # Test the broken way
    await simulate_race_condition("naive")
    
    # Reset version manually for the next test run
    async with httpx.AsyncClient() as client:
        # To make sure our secure test starts fresh, we can restart our test script 
        pass
        
    print("\n" + "="*50 + "\n")
    
    # Test the fixed way
    await simulate_race_condition("secure")

if __name__ == "__main__":
    # Make sure to run 'pip install httpx' if you don't have it
    asyncio.run(main())