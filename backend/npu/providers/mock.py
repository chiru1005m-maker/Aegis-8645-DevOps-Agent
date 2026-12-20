"""Explicit mock inference provider (only when MOCK_MODE=true or selected)."""

import random
import time

from backend.npu.providers.base import BaseInferenceProvider, InferenceResult


class MockProvider(BaseInferenceProvider):
    """Deterministic-structure mock provider honestly labeled ``simulated=True``."""

    provider_name = "mock"

    def __init__(self, model_name: str = "mock-aegis-stub"):
        self._model_name = model_name

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def is_simulated(self) -> bool:
        return True

    def is_available(self) -> bool:
        return True

    def generate(self, prompt: str, max_length: int = 512) -> InferenceResult:
        start = time.perf_counter()
        sleep_s = random.uniform(0.05, 0.2)
        time.sleep(sleep_s)

        text = self._generate_response(prompt)
        latency_ms = (time.perf_counter() - start) * 1000.0
        return InferenceResult(
            text=text,
            provider=self.provider_name,
            model_name=self._model_name,
            latency_ms=latency_ms,
            ttft_ms=None,
            tokens_per_sec=None,
            utilization_percent=None,
            simulated=True,
        )

    def _generate_response(self, prompt: str) -> str:
        lower = prompt.lower()
        if any(k in lower for k in ("generate", "fix", "code diff")):
            return self._mock_fix()
        if any(k in lower for k in ("analyze", "root cause", "error detected", "500", "exception")):
            return self._mock_analysis()
        return (
            "[MOCK MODE] Simulated response generated because MOCK_MODE=true. "
            "Configure Ollama (RTX 3050) or Ryzen AI GenAI for real local inference."
        )

    def _mock_analysis(self) -> str:
        analyses = [
            "[MOCK] Root cause: Null/missing input validation caused an unhandled exception in the handler.",
            "[MOCK] Root cause: Database connection pool exhaustion under concurrent requests or leaked connections.",
            "[MOCK] Root cause: Missing required JWT_SECRET configuration in authentication middleware.",
        ]
        return random.choice(analyses)

    def _mock_fix(self) -> str:
        fixes = [
            """--- a/api/users.py
+++ b/api/users.py
@@ -10,6 +10,9 @@
 def get_user(user_id):
+    if user_id is None:
+        raise ValueError('user_id parameter is required')
+
     return db.query(user_id)""",
            """--- a/config/database.py
+++ b/config/database.py
@@ -5,7 +5,7 @@
 DATABASE_CONFIG = {
     'host': 'localhost',
-    'pool_size': 5,
+    'pool_size': 20,
     'timeout': 30
 }""",
            """--- a/middleware/auth.py
+++ b/middleware/auth.py
@@ -15,6 +15,8 @@
 def validate_token(token):
-    secret = os.getenv('JWT_SECRET')
+    secret = os.getenv('JWT_SECRET')
+    if not secret:
+        raise RuntimeError('JWT_SECRET environment variable must be set')
     return jwt.decode(token, secret)""",
        ]
        return random.choice(fixes)
