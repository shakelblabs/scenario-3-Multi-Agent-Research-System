"""Global configuration for the multi-agent research system.

Every agent issues real ``claude-sonnet-4-6`` API calls through the Anthropic
Python SDK. The ``ANTHROPIC_API_KEY`` is loaded from a local ``.env`` file via
python-dotenv.
"""

from dotenv import load_dotenv

# Load ANTHROPIC_API_KEY (and any other vars) from a local .env file, if present.
load_dotenv()

# Model used for every agent (Search / Analysis / Synthesis / Report).
MODEL = "claude-sonnet-4-6"

# Per-agent output cap. 4000 is plenty for the structured JSON each agent returns.
MAX_TOKENS = 4000
