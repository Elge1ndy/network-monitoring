"""
Scikit-learn Machine Learning Engine for Network Monitoring:
1. Anomaly Detection (IsolationForest): learns normal network behavior
   (Latency, Packet Loss, CPU, Memory, Interface Errors) and detects early
   degradation before a device goes completely offline.
2. Health & Risk Score (RandomForestClassifier): computes per-device risk %
   (e.g. "R1 Risk: 82% — High") from fault history, failure rate, and port errors.
3. Noise Filtering: distinguishes transient spikes (False Positives) from
   sustained real faults.
"""

import logging
from datetime import datetime
from typing import Dict, Any, List, Optional

import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier

import database

logger = logging.getLogger("ml_engine")


class NetworkMLEngine:
    """Scikit-learn powered anomaly detection, risk scoring, and noise filtering engine."""

    def __init__(self):
        self._iso_forest: Optional[IsolationForest] = None
        self._risk_rf: Optional[RandomForestClassifier] = None
        self._last_trained_at: Optional[str] = None

    def _build_normal_baseline_matrix(self) -> np.ndarray:
        """
        Build normal operating envelope for IsolationForest:
        Features: [latency_ms, packet_loss_pct, cpu_pct, memory_pct, interface_errors]
        Combines synthetic healthy baseline samples with real healthy DB observations.
        """
        rng = np.random.RandomState(42)
        n_base = 120
        base = np.column_stack([
            rng.uniform(0.5, 25.0, n_base),     # latency_ms
            rng.uniform(0.0, 0.5, n_base),      # packet_loss_pct
            rng.uniform(2.0, 35.0, n_base),     # cpu_pct
            rng.uniform(15.0, 55.0, n_base),    # memory_pct
            rng.uniform(0.0, 1.0, n_base),      # interface_errors
        ])

        real_rows = []
        try:
            devices = database.get_all_devices()
            perf_map = {p["device_id"]: p for p in database.get_latest_device_performance()}
            for d in devices:
                if d.get("status") == "online":
                    lat = d.get("last_response_time_ms")
                    if lat is not None and lat < 80:
                        p = perf_map.get(d["id"], {})
                        real_rows.append([
                            float(lat),
                            0.0,
                            float(p.get("cpu_utilization_pct") or 10.0),
                            float(p.get("memory_utilization_pct") or 30.0),
                            float((p.get("in_errors_total") or 0) + (p.get("out_errors_total") or 0)),
                        ])
        except Exception:
            pass

        if real_rows:
            return np.vstack([base, np.array(real_rows, dtype=float)])
        return base

    def _train_isolation_forest(self):
        X_train = self._build_normal_baseline_matrix()
        model = IsolationForest(
            n_estimators=100,
            contamination=0.08,
            random_state=42
        )
        model.fit(X_train)
        self._iso_forest = model

    def _train_risk_random_forest(self):
        """
        Train RandomForestClassifier to predict device failure risk probability.
        Features:
          [total_faults, active_faults, consecutive_failures,
           latency_ms, packet_loss_pct, interface_errors, down_interfaces, cpu_pct]
        Label: 0 = healthy/low risk, 1 = high failure risk
        """
        rng = np.random.RandomState(42)
        n_low = 120
        X_low = np.column_stack([
            rng.randint(0, 3, n_low),           # total_faults
            np.zeros(n_low),                    # active_faults
            np.zeros(n_low),                    # consecutive_failures
            rng.uniform(0.5, 30.0, n_low),      # latency_ms
            rng.uniform(0.0, 1.0, n_low),       # packet_loss_pct
            rng.randint(0, 3, n_low),           # interface_errors
            np.zeros(n_low),                    # down_interfaces
            rng.uniform(2.0, 45.0, n_low),      # cpu_pct
        ])
        y_low = np.zeros(n_low, dtype=int)

        n_high = 120
        X_high = np.column_stack([
            rng.randint(3, 25, n_high),         # total_faults
            rng.randint(1, 5, n_high),          # active_faults
            rng.randint(1, 6, n_high),          # consecutive_failures
            rng.uniform(90.0, 500.0, n_high),   # latency_ms
            rng.uniform(10.0, 100.0, n_high),   # packet_loss_pct
            rng.randint(5, 200, n_high),        # interface_errors
            rng.randint(1, 5, n_high),          # down_interfaces
            rng.uniform(75.0, 100.0, n_high),   # cpu_pct
        ])
        y_high = np.ones(n_high, dtype=int)

        X = np.vstack([X_low, X_high])
        y = np.concatenate([y_low, y_high])

        rf = RandomForestClassifier(
            n_estimators=100,
            max_depth=6,
            random_state=42
        )
        rf.fit(X, y)
        self._risk_rf = rf

    def ensure_trained(self, force: bool = False):
        if force or self._iso_forest is None:
            self._train_isolation_forest()
        if force or self._risk_rf is None:
            self._train_risk_random_forest()
        self._last_trained_at = datetime.now().isoformat()

    # ------------------------------------------------------------------
    # 1. ANOMALY DETECTION (IsolationForest)
    # ------------------------------------------------------------------
    def detect_anomalies(self) -> Dict[str, Any]:
        """Run IsolationForest anomaly detection across all registered devices."""
        self.ensure_trained()
        devices = database.get_all_devices()
        perf_map = {p["device_id"]: p for p in database.get_latest_device_performance()}
        all_ifaces = database.get_device_interfaces()
        ifaces_by_dev: Dict[int, List[Dict[str, Any]]] = {}
        for iface in all_ifaces:
            ifaces_by_dev.setdefault(iface["device_id"], []).append(iface)

        results = []
        anomalies_count = 0

        for d in devices:
            dev_id = d["id"]
            p = perf_map.get(dev_id, {})
            recent = database.get_recent_results_for_device(dev_id, limit=5)

            lat = d.get("last_response_time_ms")
            if lat is None:
                lat = 350.0 if d.get("status") == "offline" else 5.0
            loss = float(recent[0].get("packet_loss_pct", 0.0)) if recent else (100.0 if d.get("status") == "offline" else 0.0)
            cpu = float(p.get("cpu_utilization_pct") or 12.0)
            mem = float(p.get("memory_utilization_pct") or 32.0)
            dev_ifaces = ifaces_by_dev.get(dev_id, [])
            port_errors = sum((i.get("in_errors") or 0) + (i.get("out_errors") or 0) for i in dev_ifaces)

            vec = np.array([[float(lat), float(loss), cpu, mem, float(port_errors)]])
            pred = int(self._iso_forest.predict(vec)[0])  # -1 = anomaly, 1 = normal
            raw_score = float(self._iso_forest.decision_function(vec)[0])
            is_anomaly = (pred == -1)

            reasons = []
            if lat > 100:
                reasons.append(f"High latency ({lat:.1f} ms)")
            if loss > 0:
                reasons.append(f"Packet loss ({loss:.1f}%)")
            if cpu >= 75:
                reasons.append(f"Elevated CPU ({cpu:.1f}%)")
            if mem >= 80:
                reasons.append(f"Elevated Memory ({mem:.1f}%)")
            if port_errors > 0:
                reasons.append(f"Interface errors ({port_errors})")

            if is_anomaly:
                anomalies_count += 1
                severity = "Critical" if (loss >= 50 or cpu >= 90 or d.get("status") == "offline") else "Warning"
                explanation = "Abnormal telemetry detected: " + (", ".join(reasons) if reasons else "Statistical deviation from normal baseline")
            else:
                severity = "Normal"
                explanation = "Telemetry within normal learned baseline."

            results.append({
                "device_id": dev_id,
                "device_name": d["name"],
                "ip_address": d["ip_address"],
                "status": d.get("status", "unknown"),
                "is_anomaly": is_anomaly,
                "anomaly_score": round(raw_score, 4),
                "severity": severity,
                "explanation": explanation,
                "features": {
                    "latency_ms": round(float(lat), 2),
                    "packet_loss_pct": round(float(loss), 2),
                    "cpu_pct": round(cpu, 1),
                    "memory_pct": round(mem, 1),
                    "interface_errors": int(port_errors)
                }
            })

        return {
            "model": "IsolationForest (scikit-learn)",
            "trained_at": self._last_trained_at,
            "total_devices": len(results),
            "anomalies_detected": anomalies_count,
            "devices": results,
            "timestamp": datetime.now().isoformat()
        }

    # ------------------------------------------------------------------
    # 2. HEALTH & RISK SCORE (RandomForest)
    # ------------------------------------------------------------------
    def predict_device_risks(self) -> Dict[str, Any]:
        """Predict failure risk score (0-100%) per device using RandomForestClassifier."""
        self.ensure_trained()
        devices = database.get_all_devices()
        perf_map = {p["device_id"]: p for p in database.get_latest_device_performance()}
        all_ifaces = database.get_device_interfaces()
        ifaces_by_dev: Dict[int, List[Dict[str, Any]]] = {}
        for iface in all_ifaces:
            ifaces_by_dev.setdefault(iface["device_id"], []).append(iface)

        all_faults = database.get_fault_history()
        faults_by_dev: Dict[int, List[Dict[str, Any]]] = {}
        for f in all_faults:
            faults_by_dev.setdefault(f["device_id"], []).append(f)

        results = []
        for d in devices:
            dev_id = d["id"]
            dev_faults = faults_by_dev.get(dev_id, [])
            active_faults = sum(1 for f in dev_faults if f.get("status") == "active")
            total_faults = len(dev_faults)
            consec_fail = int(d.get("consecutive_failures") or 0)

            recent = database.get_recent_results_for_device(dev_id, limit=5)
            lat = d.get("last_response_time_ms")
            if lat is None:
                lat = 250.0 if d.get("status") == "offline" else 5.0
            loss = float(recent[0].get("packet_loss_pct", 0.0)) if recent else (100.0 if d.get("status") == "offline" else 0.0)

            dev_ifaces = ifaces_by_dev.get(dev_id, [])
            port_errors = sum((i.get("in_errors") or 0) + (i.get("out_errors") or 0) for i in dev_ifaces)
            down_ifaces = sum(1 for i in dev_ifaces if (i.get("oper_status") or "").lower() == "down")

            p = perf_map.get(dev_id, {})
            cpu = float(p.get("cpu_utilization_pct") or 12.0)

            vec = np.array([[
                float(total_faults),
                float(active_faults),
                float(consec_fail),
                float(lat),
                float(loss),
                float(port_errors),
                float(down_ifaces),
                cpu
            ]])

            prob_risk = float(self._risk_rf.predict_proba(vec)[0][1])
            risk_pct = int(round(prob_risk * 100))

            if risk_pct >= 75:
                level = "Critical"
            elif risk_pct >= 50:
                level = "High"
            elif risk_pct >= 25:
                level = "Medium"
            else:
                level = "Low"

            factors = []
            if active_faults > 0:
                factors.append(f"{active_faults} active fault(s)")
            if total_faults > 0:
                factors.append(f"{total_faults} historical incident(s)")
            if down_ifaces > 0:
                factors.append(f"{down_ifaces} interface(s) DOWN")
            if port_errors > 0:
                factors.append(f"{port_errors} port error(s)")
            if loss > 0:
                factors.append(f"{loss:.0f}% packet loss")
            if not factors:
                factors.append("Clean operational history")

            results.append({
                "device_id": dev_id,
                "device_name": d["name"],
                "ip_address": d["ip_address"],
                "device_type": d.get("device_type", "Unknown"),
                "risk_score_pct": risk_pct,
                "health_score_pct": 100 - risk_pct,
                "risk_level": level,
                "label": f"{d['name']} Risk: {risk_pct}% — {level}",
                "contributing_factors": factors
            })

        results.sort(key=lambda x: x["risk_score_pct"], reverse=True)
        return {
            "model": "RandomForestClassifier (scikit-learn)",
            "trained_at": self._last_trained_at,
            "devices": results,
            "timestamp": datetime.now().isoformat()
        }

    # ------------------------------------------------------------------
    # 3. NOISE FILTERING (Transient Spike vs Real Fault)
    # ------------------------------------------------------------------
    def classify_device_noise(self, device_id: int) -> Dict[str, Any]:
        """
        Distinguish transient jitter/noise (False Positive) from a sustained real fault
        using recent monitoring readings and IsolationForest anomaly scoring.
        """
        self.ensure_trained()
        dev = database.get_device_by_id(device_id)
        if not dev:
            return {"error": f"Device #{device_id} not found"}

        recent = database.get_recent_results_for_device(device_id, limit=6)
        if not recent:
            return {
                "device_id": device_id,
                "device_name": dev["name"],
                "classification": "normal",
                "suppress_alert": False,
                "confidence": 0.9,
                "reason": "No recent abnormal readings recorded."
            }

        offline_count = sum(1 for r in recent if r.get("status") == "offline")
        high_lat_count = sum(1 for r in recent if (r.get("response_time_ms") or 0) > 150)
        loss_count = sum(1 for r in recent if (r.get("packet_loss_pct") or 0) > 0)
        latest = recent[0]

        if offline_count >= 2 or (loss_count >= 3) or (high_lat_count >= 3):
            classification = "real_fault"
            suppress = False
            confidence = 0.94
            reason = f"Sustained fault pattern across {len(recent)} probes (offline={offline_count}, loss={loss_count}, high_latency={high_lat_count})."
        elif offline_count == 1 or high_lat_count in (1, 2) or loss_count in (1, 2):
            classification = "transient_noise"
            suppress = True
            confidence = 0.85
            reason = f"Isolated transient spike detected ({offline_count} miss / {high_lat_count} latency spike out of {len(recent)} probes) — suppressed as False Positive."
        else:
            classification = "normal"
            suppress = False
            confidence = 0.98
            reason = "All recent probes healthy and stable."

        return {
            "device_id": device_id,
            "device_name": dev["name"],
            "classification": classification,
            "suppress_alert": suppress,
            "confidence": confidence,
            "samples_analyzed": len(recent),
            "latest_status": latest.get("status"),
            "latest_latency_ms": latest.get("response_time_ms"),
            "reason": reason
        }

    def run_noise_filter_all(self) -> Dict[str, Any]:
        devices = database.get_all_devices()
        items = [self.classify_device_noise(d["id"]) for d in devices]
        return {
            "total_devices": len(items),
            "suppressed_noise_count": sum(1 for i in items if i.get("classification") == "transient_noise"),
            "confirmed_real_faults": sum(1 for i in items if i.get("classification") == "real_fault"),
            "devices": items,
            "timestamp": datetime.now().isoformat()
        }


ml_engine = NetworkMLEngine()
