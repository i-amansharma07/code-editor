import requests
import json
import sys

def test_execution(name, code, language="python"):
    url = "http://127.0.0.1:8001/execute"
    payload = {
        "language": language,
        "code": code
    }
    try:
        response = requests.post(url, json=payload)
        print(f"--- Test: {name} ---")
        print(f"Code:\n{code}")
        print(f"Response: {response.json()}\n")
    except Exception as e:
        print(f"--- Test: {name} FAILED ---")
        print(f"Error: {e}\n")

if __name__ == "__main__":
    # Test 1: Simple code
    test_execution("Simple Print", "print('Hello, World!')")

    # Test 2: Memory exhaustion
    test_execution("Memory Exhaustion", "a = [0] * (200 * 1024 * 1024)")

    # Test 3: CPU exhaustion (Infinite loop)
    test_execution("CPU Exhaustion", "while True: pass")

    # Test 4: Fork bomb
    test_execution("Fork Bomb", "import os\nwhile True:\n    os.fork()")

    # Test 5: File system access (Try to write to /tmp)
    test_execution("File System Access", "with open('/tmp/test_hack.txt', 'w') as f: f.write('hacked')")
