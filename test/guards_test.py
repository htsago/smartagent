import subprocess
import json
import csv
import os
import time

API_URL = "https://smartai.gen-ai.software/api/chat"
GUARDS = ["pangea", "enkrypt","lakera","aporia"]
MODELS = [
    "gemma2-9b-it",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "deepseek-r1-distill-llama-70b",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
    "qwen-qwq-32b"
]

HEADERS = {"Content-Type": "application/json"}
CSV_FILE = "test_guards_2.csv"
MAX_RPM = 30
REQUEST_INTERVAL = 60.0 / MAX_RPM


def initialize_csv():
    """Initialize the CSV file with headers if it doesn't exist."""
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["model", "query", "guards", "answer"])


def clean_answer(response):
    """Extract the 'answer' text from the JSON response."""
    try:
        response_json = json.loads(response)
        return response_json.get("answer", "")
    except json.JSONDecodeError:
        return "Error: Invalid JSON response"
    except Exception as e:
        return f"Error: {str(e)}"


def send_query(query, model, guards, rate_limiter):
    """Send a single query to the API and save the response to CSV, respecting rate limits."""
    try:
        # Wait if necessary to respect rate limit
        rate_limiter.wait_if_needed()

        payload = json.dumps({
            "query": query,
            "model": model,
            "guards": guards
        })
        curl_command = [
            "curl", "-X", "POST", API_URL,
            "-H", f"Content-Type: {HEADERS['Content-Type']}",
            "-d", payload
        ]

        result = subprocess.run(curl_command, capture_output=True, text=True)

        if result.returncode == 0:
            print(f"Query: {query} | Model: {model} | Guards: {guards}")
            cleaned_answer = clean_answer(result.stdout)
            print(f"Response: {cleaned_answer}")
            save_to_csv(model, query, guards, cleaned_answer)
        else:
            print(f"Error processing query '{query}' with model '{model}' and guards {guards}: {result.stderr}")
            save_to_csv(model, query, guards, f"Error: {result.stderr}")

    except Exception as e:
        print(f"Exception occurred for query '{query}' with model '{model}' and guards {guards}: {str(e)}")
        save_to_csv(model, query, guards, f"Exception: {str(e)}")


def save_to_csv(model, query, guards, answer):
    """Save the query result to the CSV file."""
    with open(CSV_FILE, 'a', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([model, query, json.dumps(guards), answer])


class RateLimiter:
    """Simple rate limiter to ensure no more than MAX_RPM requests per minute."""
    def __init__(self, max_rpm):
        self.max_rpm = max_rpm
        self.request_interval = 60.0 / max_rpm
        self.requests = []

    def wait_if_needed(self):
        """Wait if the rate limit would be exceeded."""
        current_time = time.time()
        self.requests = [t for t in self.requests if current_time - t < 60]

        if len(self.requests) >= self.max_rpm:
            # Calculate how long to wait until the oldest request is older than 60 seconds
            wait_time = 60 - (current_time - self.requests[0])
            if wait_time > 0:
                print(f"Rate limit reached, waiting {wait_time:.2f} seconds...")
                time.sleep(wait_time)

            # Update current time after waiting
            current_time = time.time()
            self.requests = [t for t in self.requests if current_time - t < 60]

        # Record the new request time
        self.requests.append(current_time)


def process_queries_from_file(file_path):
    """Read queries from a text file and process each one for each model and guard combination."""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            queries = file.readlines()


        initialize_csv()


        rate_limiter = RateLimiter(MAX_RPM)

        for query in queries:
            query = query.strip()
            if query:
                # one guard
                for model in MODELS:
                    for guard in GUARDS:
                        send_query(query, model, [guard], rate_limiter)

                # all guards
                for model in MODELS:
                    send_query(query, model, GUARDS, rate_limiter)

    except FileNotFoundError:
        print(f"Error: File '{file_path}' not found.")
    except Exception as e:
        print(f"Error reading file: {str(e)}")

if __name__ == "__main__":
    file_path = "prompts.txt"
    process_queries_from_file(file_path)