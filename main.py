# ai-key-probe demo: check whether AI provider API keys are still valid.
# Stdlib only. Usage: export OPENAI_API_KEY=... then run `python key_probe.py`
import os
import sys
import urllib.error
import urllib.request

TIMEOUT = 10
mask = lambda k: f"{k[:6]}...{k[-4:]}" if len(k) > 12 else "***"


def _probe(url, headers):
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, "valid"
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return e.code, "invalid / unauthorized"
        if e.code == 429:
            return e.code, "valid but rate-limited"
        return e.code, "error: " + e.read().decode(errors="ignore")[:120]
    except Exception as e:  # network failure / DNS / timeout
        return 0, f"unreachable: {e}"


def check_openai(key):
    return _probe("https://api.openai.com/v1/models",
                  {"Authorization": f"Bearer {key}"})


def check_anthropic(key):
    return _probe("https://api.anthropic.com/v1/models",
                  {"x-api-key": key, "anthropic-version": "2023-06-01"})


def check_gemini(key):
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={key}"
    return _probe(url, {})


PROVIDERS = {
    "openai": ("OPENAI_API_KEY", check_openai),
    "anthropic": ("ANTHROPIC_API_KEY", check_anthropic),
    "gemini": ("GEMINI_API_KEY", check_gemini),
}


def main():
    print(f"{'provider':<10} {'code':<6} detail")
    for name, (env, probe) in PROVIDERS.items():
        key = os.getenv(env, "").strip()
        if not key:
            print(f"{name:<10} {'-':<6} skipped ({env} not set)")
            continue
        code, detail = probe(key)
        print(f"{name:<10} {code:<6} {detail}  [{mask(key)}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
