import httpx
import time

API_URL = "https://ark.ap-southeast.bytepluses.com/api/v3/chat/completions"  # Change to your endpoint
API_KEY = "0b2875db-ebf2-4a18-89fa-552d4a564e8e"  # Change to your key
MODEL = "deepseek-r1-250528"      # Change to your model

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}

def count_tokens(text):
    # Naive token count: 1 token ≈ 4 chars (for English, rough estimate)
    return len(text) // 4

def test_max_input_tokens(max_input_tokens):
    print(f"Testing max input tokens: {max_input_tokens}")
    prompt = "A" * (max_input_tokens * 4)  # Approximate
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1
    }
    try:
        response = httpx.post(API_URL, headers=HEADERS, json=data, timeout=120)
        print("Status:", response.status_code)
        print("Response:", response.text[:200])
    except httpx.ReadTimeout:
        print("❌ ReadTimeout: The server took too long to respond.")
    except Exception as e:
        print(f"❌ Exception: {e}")

def test_max_output_tokens(max_output_tokens):
    print(f"Testing max output tokens: {max_output_tokens}")
    prompt = "Say 'hello' repeatedly until you reach the max token limit."
    data = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_output_tokens
    }
    response = httpx.post(API_URL, headers=HEADERS, json=data)
    print("Status:", response.status_code)
    print("Response:", response.text[:200])

def test_context_window(context_window):
    print(f"Testing context window: {context_window}")
    # Fill up the context with alternating user/assistant messages
    messages = []
    token_budget = context_window
    while token_budget > 20:
        msg = "A" * 40  # ~10 tokens
        messages.append({"role": "user", "content": msg})
        token_budget -= 10
        messages.append({"role": "assistant", "content": msg})
        token_budget -= 10
    data = {
        "model": MODEL,
        "messages": messages,
        "max_tokens": 1
    }
    response = httpx.post(API_URL, headers=HEADERS, json=data)
    print("Status:", response.status_code)
    print("Response:", response.text[:200])

def test_rate_limit(requests_per_minute):
    print(f"Testing rate limit: {requests_per_minute} RPM")
    successes = 0
    failures = 0
    for i in range(requests_per_minute + 5):
        data = {
            "model": MODEL,
            "messages": [{"role": "user", "content": "Ping"}],
            "max_tokens": 1
        }
        response = httpx.post(API_URL, headers=HEADERS, json=data)
        if response.status_code == 200:
            successes += 1
        else:
            failures += 1
            print(f"Failed at request {i+1}: {response.status_code} {response.text[:100]}")
        time.sleep(60.0 / requests_per_minute)
    print(f"Successes: {successes}, Failures: {failures}")

if __name__ == "__main__":
    # Set these based on your model's documentation
    max_input_tokens = 96000
    max_output_tokens = 16000
    context_window = 96000
    requests_per_minute = 15  # or 5000k for TPM

    test_max_input_tokens(max_input_tokens)
    test_max_output_tokens(max_output_tokens)
    test_context_window(context_window)