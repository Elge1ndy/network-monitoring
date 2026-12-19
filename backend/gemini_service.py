"""
Async Gemini AI Service (gemini_service.py)
Uses gemini-3-flash-preview over non-blocking httpx.AsyncClient for fast,
on-demand NOC fault analysis and remediation guidance without ever blocking GNS3 polling.
Falls back cleanly to local scikit-learn ML insights if GEMINI_API_KEY is not configured.
"""

import os
import time
import logging
from datetime import datetime
from typing import Dict, Any, Optional

import httpx

import database
from ml_engine import ml_engine

logger = logging.getLogger("gemini_service")

GEMINI_MODEL = "gemini-3-flash-preview"
GEMINI_ENDPOINT = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"


class GeminiNOCService:
    """Non-blocking Gemini 3 Flash Preview client for NOC troubleshooting."""

    def _get_api_key(self) -> str:
        return (
            os.environ.get("GEMINI_API_KEY")
            or database.get_setting("gemini_api_key", "")
            or ""
        ).strip()

    async def _call_gemini(self, prompt: str) -> Optional[str]:
        api_key = self._get_api_key()
        if not api_key:
            return None

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 600},
        }
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(
                    GEMINI_ENDPOINT,
                    params={"key": api_key},
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates") or []
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts") or []
                    if parts:
                        return parts[0].get("text", "").strip()
        except Exception as exc:
            logger.warning("Gemini API call failed: %s", exc)
        return None

    async def analyze_network_health(self, question: Optional[str] = None) -> Dict[str, Any]:
        """Combine local scikit-learn telemetry with async Gemini 3 Flash Preview explanation."""
        t0 = time.perf_counter()
        risk = ml_engine.predict_device_risks()
        anomalies = ml_engine.detect_anomalies()

        top_risks = sorted(
            risk.get("devices", []),
            key=lambda d: d.get("risk_percent", d.get("risk_score", 0)),
            reverse=True,
        )[:5]
        flagged = [d for d in anomalies.get("devices", []) if d.get("is_anomaly")]

        summary_lines = [
            f"- {d['device_name']}: Risk {d.get('risk_percent', d.get('risk_score', 0))}% ({d.get('risk_level', 'Low')})"
            for d in top_risks
        ]
        prompt = (
            "You are a concise Network Operations Center (NOC) engineer. "
            "Respond in clear Arabic with exact Cisco IOS commands when relevant.\n"
            f"Top Device Risks:\n" + "\n".join(summary_lines) + "\n"
            f"Anomalous Devices Count: {len(flagged)}\n"
            f"User Question: {question or 'لخّص حالة الشبكة الحالية وأهم إجراء وقائي مطلوب.'}"
        )

        ai_text = await self._call_gemini(prompt)
        used_gemini = ai_text is not None

        if not ai_text:
            top_str = "، ".join(
                f"{d['device_name']} ({d.get('risk_percent', d.get('risk_score', 0))}%)" for d in top_risks[:3]
            ) or "لا توجد أجهزة عالية الخطورة"
            ai_text = (
                f"[تحليل محلي عبر scikit-learn — أضف GEMINI_API_KEY لتفعيل {GEMINI_MODEL}]\n"
                f"أعلى الأجهزة خطورة: {top_str}. عدد الأجهزة ذات الشذوذ: {len(flagged)}."
            )

        return {
            "success": True,
            "model": GEMINI_MODEL if used_gemini else "local-scikit-learn-fallback",
            "gemini_active": used_gemini,
            "analysis": ai_text,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
            "timestamp": datetime.now().isoformat(),
        }


gemini_service = GeminiNOCService()
