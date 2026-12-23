# Ask the data

Install the dashboard and optional AI group with `python -m pip install -r requirements.txt`. The SQL engine, pipeline and notebooks need neither the Gemini SDK nor a key. [Google lists the stable model and standard free tier](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite#pricing). Confirm [project limits](https://aistudio.google.com/docs/rate-limits) before use. Free-tier availability and quota can change. The application never provisions resources or switches models.

## Credentials

Use an authorized free project. Set process environment variables or copy the following placeholder into the ignored `.streamlit/secrets.toml` locally. On the existing Cloud app use Manage app → Settings → Secrets. Keep both values quoted. Never paste private credentials into the question field, notebook, issue or a tracked file.

```toml
GEMINI_API_KEY = "REPLACE_PRIVATELY"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

Each value resolves from the environment, then Streamlit secrets, then the model default or an absent key. Streamlit can expose top-level settings as environment variables. Avoid conflicting copies. The CLI reads the process environment and local TOML explicitly. No .env loader runs. [Manage keys in AI Studio](https://aistudio.google.com/docs/api-key) and replace exposed keys.

## Boundaries

The [official SDK](https://googleapis.github.io/python-genai/) sends one generate_content request on submission with a fixed routing instruction, JSON schema and up to 280 characters of user text. No uploaded files, dataset rows, results or conversation history are sent. Submit only public questions. Text screening is a precaution and cannot guarantee detection of sensitive input. The process allows 12 requests per minute and each session allows four. Each request has one attempt, a 15-second HTTP timeout and 512 output tokens. These local limits reset on restart and cannot enforce a global quota.

Each session keeps six successful questions and validated routes keyed by the submitted question including filters, model and snapshot. Identical submissions can reuse a route. Local examples, navigation and reruns cost no requests. Missing access, malformed responses and quotas leave local examples available. Verify scope before relying on a selection. Language can be misinterpreted.

The router accepts a finite set of operations, measures and labels plus bounded dates or an official question number. SQL is application-owned. The evidence panel shows the validated request and real statements or the prepared report and calculation. Official populations and published inference are fixed. Weekly trends count orders, rankings descend by metric, and individual records, exact placement hours, arbitrary SQL and new subgroup tests are outside scope.

## Verification

Run `python -m pytest tests/test_assistant.py` for mock routing, refusal paths, real analytical dispatch and offline controls. The optional `python -m zippto_night_owl.smoke --live` sends at most three public questions and records sanitized outcomes under artifacts/gemini_smoke.json. It stops on provider failure.

On 23 December 2026 from 09:42:12 to 09:42:18 UTC the configured local gemini-3.5-flash-lite accepted three requests. The returned requests resolved to Q6, Mumbai night purchases since launch (8,973) and the published forecast (14,322.7). Results came from the local snapshot. The initial exact-object comparison flagged explicit launch dates on Mumbai. Replaying the received responses with defaults normalized confirmed the same scope and numerical evidence. These examples establish local connectivity only. They do not measure general routing accuracy or confirm a hosted credential.

A separate live check through the public dashboard at 10:03:06 UTC on 23 December returned the configured Gemini route and local Q6 evidence for both time bands. See [the deployment record](DEPLOYMENT.md). No private settings were retrieved from the hosted service.

## Release 21

See the [extended methods and results](ROUTING_STUDY.md) and [evaluation card](EVALUATION.md).
