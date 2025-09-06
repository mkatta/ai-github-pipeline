import os
import requests
import json

# === Configuration ===
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
REPO = os.getenv("GITHUB_REPOSITORY")
PR_NUMBER = os.getenv("GITHUB_PR_NUMBER")
JOB_STATUS = os.getenv("JOB_STATUS")

# Ollama Settings
OLLAMA_URL = "http://localhost:11434/api/generate"  # Ollama on same machine
OLLAMA_MODEL = "llama3"

def ai_summarize_failure(error_log):
    """Ask Llama3 to explain the failure in simple terms"""
    prompt = f"""
    You are an AI DevOps assistant. Explain this CI/CD failure in simple,
    non-technical language for a student report.

    Failure: {error_log}

    Include:
    1. What went wrong
    2. Why it matters
    3. How to fix it

    Keep under 100 words.
    """
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False
            },
            timeout=60
        )
        return response.json()["response"].strip()
    except Exception as e:
        return f"❌ AI error: {e}"

def post_comment(body):
    """Post comment on GitHub PR"""
    url = f"https://api.github.com/repos/{REPO}/issues/{PR_NUMBER}/comments"
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }
    data = {"body": body}
    response = requests.post(url, headers=headers, json=data)
    if response.status_code == 201:
        print("✅ Comment posted on PR!")
    else:
        print(f"❌ Failed to comment: {response.status_code}, {response.text}")

def trigger_retry_advice():
    """Ask AI if we should retry after fix"""
    prompt = """
    A GitHub Actions pipeline failed in the 'deploy' stage due to 'exit 1'.
    Should we trigger a new pipeline after fixing the script?
    Answer YES or NO, then one sentence reason.
    """
    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False}
        )
        ai_response = response.json()["response"].strip().upper()
        if "YES" in ai_response:
            post_comment("🔁 **AI Decision**: Retry recommended after fix!")
        else:
            post_comment("🛑 **AI Decision**: Retry not advised.")
    except:
        post_comment("⚠️ AI could not decide on retry.")

# === Main Execution ===
if __name__ == "__main__":
    print("🤖 AI analyzing GitHub Actions result...")

    if JOB_STATUS == "failure":
        explanation = ai_summarize_failure("The 'deploy' stage failed due to 'exit 1'.")
        comment = f"""
        🤖 **AI Pipeline Analyst**

        {explanation}

        **Pipeline Status**: ❌ Failed
        """
        post_comment(comment)
        trigger_retry_advice()
    else:
        post_comment("✅ Pipeline succeeded! No issues found.")