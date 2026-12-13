"""One-command deploy of Agrichain AI to Hugging Face Spaces (free Docker Space).

Usage (from the agrichain folder):   python deploy_hf.py [space-name]
  1. Logs you in to Hugging Face if needed (paste a token with Write access; it is not shown).
  2. Creates the public Docker Space <your-username>/<space-name> (default: agrichain-ai) if it doesn't exist.
  3. Optionally stores the API keys from .env as private Space secrets (asks first; keys are never printed).
  4. Uploads the app, leaving out .env, the local database and caches.
  5. Waits for the build and checks that the live site answers.
"""
import sys
import time
import urllib.request
from pathlib import Path

try:
    from huggingface_hub import HfApi, get_token, login
except ImportError:
    sys.exit("huggingface_hub is missing. Run:  pip install -U huggingface_hub")

HERE = Path(__file__).resolve().parent
NAME = sys.argv[1] if len(sys.argv) > 1 else "agrichain-ai"
IGNORE = [".env", ".env.local", "*.db", "**/__pycache__/**", "*.pyc", "deploy_hf.py", "deploy.ps1"]
SECRET_KEYS = ["GEMINI_API_KEY", "GEMINI_MODEL", "OPENROUTER_API_KEY", "OPENROUTER_MODEL"]


def read_env():
    env = {}
    f = HERE / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def main():
    if not get_token():
        print("Log in to Hugging Face. Create a token with 'Write' access at https://huggingface.co/settings/tokens")
        login(add_to_git_credential=False)
    api = HfApi()
    user = api.whoami()["name"]
    repo_id = f"{user}/{NAME}"
    url = f"https://{repo_id.replace('/', '-').replace('_', '-').replace('.', '-').lower()}.hf.space"
    print(f"Account: {user}\nSpace:   https://huggingface.co/spaces/{repo_id}")

    api.create_repo(repo_id, repo_type="space", space_sdk="docker", exist_ok=True, private=False)
    print("Space ready.")

    env = {k: v for k, v in read_env().items() if k in SECRET_KEYS and v}
    if env:
        names = ", ".join(env)
        ans = input(f"Store {names} from .env as private secrets in the Space (needed for the AI assistant)? [y/N] ")
        if ans.strip().lower() in ("y", "yes"):
            for k, v in env.items():
                api.add_space_secret(repo_id, k, v)
            print(f"Saved secrets: {names} (values not shown).")
        else:
            print("Skipped secrets: the assistant will use the rule-based bot.")

    print("Uploading the app (this can take a minute)...")
    api.upload_folder(folder_path=str(HERE), repo_id=repo_id, repo_type="space", ignore_patterns=IGNORE,
                      commit_message="Deploy Agrichain AI")
    print("Uploaded. Building on Hugging Face (usually 3-6 minutes)...")

    stage, start = None, time.time()
    while time.time() - start < 20 * 60:
        stage = api.get_space_runtime(repo_id).stage
        print(f"  {int(time.time() - start):>4}s  {stage}", flush=True)
        if stage == "RUNNING" or stage in ("BUILD_ERROR", "RUNTIME_ERROR", "CONFIG_ERROR", "NO_APP_FILE"):
            break
        time.sleep(20)
    if stage != "RUNNING":
        sys.exit(f"Build did not finish ({stage}). Open the Space page above and check the Logs tab.")

    for _ in range(12):
        try:
            with urllib.request.urlopen(f"{url}/api/meta", timeout=20) as r:
                if r.status == 200:
                    print(f"\nLIVE: {url}\nDemo IDs: farmer1 · buyer1 · seller1   Public trace: {url}/#trace/TOM-0004")
                    return
        except Exception:
            pass
        time.sleep(10)
    print(f"\nThe Space is running but did not answer yet. Try in a minute: {url}")


if __name__ == "__main__":
    main()
