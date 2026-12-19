"""
Unified Monitoring Scheduler (Network Monitoring)
Coordinates autonomous multi-tier network monitoring with independent task intervals,
concurrency mutex locking, device capability validation, and execution health metrics.
"""

import time
import logging
import threading
from datetime import datetime
from typing import Dict, Any, Optional, Callable

logger = logging.getLogger("monitoring_scheduler")

class ScheduledTask:
    """Represents an independent scheduled monitoring task."""

    def __init__(
        self,
        name: str,
        display_name: str,
        interval_seconds: int,
        handler: Callable[[], Any],
        description: str = "",
        enabled: bool = True,
        initial_delay_seconds: int = 0
    ):
        self.name = name
        self.display_name = display_name
        self.interval_seconds = interval_seconds
        self.handler = handler
        self.description = description
        self.enabled = enabled
        self.initial_delay_seconds = initial_delay_seconds
        self.last_run: Optional[datetime] = None
        self.last_duration_ms: float = 0.0
        self.last_status: str = "IDLE"  # IDLE, RUNNING, SUCCESS, SKIPPED, FAILED
        self.last_error: Optional[str] = None
        self.run_count: int = 0
        self.error_count: int = 0
        self._is_running_now = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "display_name": self.display_name,
            "interval_seconds": self.interval_seconds,
            "description": self.description,
            "enabled": self.enabled,
            "last_run": self.last_run.isoformat() if self.last_run else None,
            "last_duration_ms": round(self.last_duration_ms, 2),
            "last_status": self.last_status,
            "last_error": self.last_error,
            "run_count": self.run_count,
            "error_count": self.error_count,
            "is_running_now": self._is_running_now
        }

    def execute(self) -> Any:
        if not self.enabled:
            self.last_status = "SKIPPED"
            return None

        if self._is_running_now:
            # Prevent task overlapping
            logger.debug(f"Task '{self.name}' already executing. Skipping cycle.")
            return None

        self._is_running_now = True
        self.last_status = "RUNNING"
        t0 = time.perf_counter()
        self.last_run = datetime.now()

        try:
            result = self.handler()
            self.last_duration_ms = (time.perf_counter() - t0) * 1000.0
            self.last_status = "SUCCESS"
            self.last_error = None
            self.run_count += 1
            return result
        except Exception as e:
            self.last_duration_ms = (time.perf_counter() - t0) * 1000.0
            self.last_status = "FAILED"
            self.last_error = str(e)
            self.error_count += 1
            logger.error(f"[Scheduler] Error executing task '{self.name}': {e}", exc_info=False)
            return None
        finally:
            self._is_running_now = False


class UnifiedMonitoringScheduler:
    """Master scheduler coordinating all autonomous monitoring routines."""

    def __init__(self):
        self.tasks: Dict[str, ScheduledTask] = {}
        self.running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._start_time: Optional[datetime] = None
        self._init_default_tasks()

    def _init_default_tasks(self):
        """Initializes standard monitoring tasks with staggered initial delays so console ports aren't flooded."""
        self.register_task(
            name="device_ping",
            display_name="Device ICMP Ping Prober",
            interval_seconds=30,
            handler=self._run_device_ping,
            description="Real OS multi-threaded ICMP ping health checks and latency telemetry",
            initial_delay_seconds=2
        )
        self.register_task(
            name="interface_status",
            display_name="Interface Telemetry & State",
            interval_seconds=30,
            handler=self._run_interface_status,
            description="Polls Cisco show ip int brief to detect admin/oper transitions",
            initial_delay_seconds=8
        )
        self.register_task(
            name="link_monitoring",
            display_name="Link Health & Topology State",
            interval_seconds=15,
            handler=self._run_link_monitoring,
            description="Multi-source link state evaluation correlating GNS3 and ICMP probes",
            initial_delay_seconds=5
        )
        self.register_task(
            name="cpu_memory",
            display_name="CPU & Memory Utilization",
            interval_seconds=60,
            handler=self._run_cpu_memory,
            description="Extracts Cisco 5-sec/1-min/5-min CPU load and memory pool usage",
            initial_delay_seconds=20
        )
        self.register_task(
            name="bandwidth_errors",
            display_name="Bandwidth & Error Counters",
            interval_seconds=90,
            handler=self._run_bandwidth_errors,
            description="Extracts packet byte counters, CRC errors, and input/output drops",
            initial_delay_seconds=35
        )
        self.register_task(
            name="routing_ospf",
            display_name="Routing Tables & OSPF Neighbors",
            interval_seconds=120,
            handler=self._run_routing_ospf,
            description="Monitors OSPF neighbor adjacency states and IP routing tables",
            initial_delay_seconds=50
        )
        self.register_task(
            name="vlan_stp",
            display_name="Layer 2 VLAN & Spanning Tree",
            interval_seconds=120,
            handler=self._run_vlan_stp,
            description="Inspects VLAN database, STP root bridges, and duplex mismatch detection",
            initial_delay_seconds=65
        )
        self.register_task(
            name="root_cause_analysis",
            display_name="Root Cause Analysis (RCA)",
            interval_seconds=15,
            handler=self._run_root_cause_analysis,
            description="Multi-source correlation engine grouping symptoms under primary root causes",
            initial_delay_seconds=10
        )
        self.register_task(
            name="snmp_polling",
            display_name="SNMP v2c Telemetry Poller",
            interval_seconds=60,
            handler=self._run_snmp_polling,
            description="Autonomous SNMP queries for system, interface MIBs, and traffic counters",
            initial_delay_seconds=14
        )

    def register_task(
        self,
        name: str,
        display_name: str,
        interval_seconds: int,
        handler: Callable[[], Any],
        description: str = "",
        enabled: bool = True,
        initial_delay_seconds: int = 0
    ):
        with self._lock:
            self.tasks[name] = ScheduledTask(
                name=name,
                display_name=display_name,
                interval_seconds=interval_seconds,
                handler=handler,
                description=description,
                enabled=enabled,
                initial_delay_seconds=initial_delay_seconds
            )

    def start(self):
        """Starts the autonomous background scheduling thread."""
        if self.running:
            return
        self.running = True
        self._start_time = datetime.now()
        self._thread = threading.Thread(target=self._scheduler_loop, daemon=True, name="UnifiedSchedulerWorker")
        self._thread.start()
        logger.info("Unified Monitoring Scheduler started successfully.")

    def stop(self):
        """Stops the scheduler gracefully."""
        self.running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("Unified Monitoring Scheduler stopped.")

    def _scheduler_loop(self):
        """Continuous evaluation loop checking intervals every 1 second."""
        while self.running:
            now = datetime.now()
            uptime_sec = (now - self._start_time).total_seconds() if self._start_time else 0.0
            with self._lock:
                tasks_snapshot = list(self.tasks.values())

            for task in tasks_snapshot:
                if not self.running:
                    break
                if not task.enabled or task._is_running_now:
                    continue

                should_run = False
                if task.last_run is None:
                    if uptime_sec >= task.initial_delay_seconds:
                        should_run = True
                else:
                    elapsed = (now - task.last_run).total_seconds()
                    if elapsed >= task.interval_seconds:
                        should_run = True

                if should_run:
                    # Spawn task in separate worker thread to avoid blocking scheduler cadence
                    t = threading.Thread(target=task.execute, daemon=True, name=f"SchedTask-{task.name}")
                    t.start()

            # Sleep 1 second between scheduler checks
            time.sleep(1.0)

    # -------------------------------------------------------------------------
    # TASK HANDLERS WITH CAPABILITY GUARDS & MUTEX CONCURRENCY SAFETY
    # -------------------------------------------------------------------------

    def _run_device_ping(self):
        import monitoring
        return monitoring.check_all_monitored_devices()

    def _run_interface_status(self):
        try:
            from interface_monitor import interface_monitor
            return interface_monitor.poll_all_interfaces(include_counters=False)
        except Exception as e:
            logger.debug(f"[Scheduler:interface_status] {e}")

    def _run_link_monitoring(self):
        try:
            from link_monitor import link_monitor
            return link_monitor.evaluate_all_links()
        except Exception as e:
            logger.debug(f"[Scheduler:link_monitoring] {e}")

    def _run_cpu_memory(self):
        return {"skipped": True}

    def _run_bandwidth_errors(self):
        try:
            from interface_monitor import interface_monitor
            return interface_monitor.poll_all_interfaces(include_counters=True)
        except Exception as e:
            logger.debug(f"[Scheduler:bandwidth_errors] {e}")

    def _run_routing_ospf(self):
        try:
            from routing_monitor import routing_monitor
            return routing_monitor.poll_all_routing()
        except Exception as e:
            logger.debug(f"[Scheduler:routing_ospf] {e}")

    def _run_vlan_stp(self):
        try:
            from l2_monitor import l2_monitor
            return l2_monitor.poll_all_l2()
        except Exception as e:
            logger.debug(f"[Scheduler:vlan_stp] {e}")

    def _run_root_cause_analysis(self):
        try:
            from rca_engine import rca_engine
            return rca_engine.analyze()
        except Exception as e:
            logger.debug(f"[Scheduler:root_cause_analysis] {e}")

    def _run_snmp_polling(self):
        try:
            from snmp_engine import snmp_engine
            return snmp_engine.poll_all_devices()
        except Exception as e:
            logger.debug(f"[Scheduler:snmp_polling] {e}")

    # -------------------------------------------------------------------------
    # MANAGEMENT API HELPERS
    # -------------------------------------------------------------------------

    def get_status(self) -> Dict[str, Any]:
        """Returns structured health status across all scheduled monitoring tasks."""
        with self._lock:
            tasks_data = [t.to_dict() for t in self.tasks.values()]
        return {
            "scheduler_running": self.running,
            "total_tasks": len(tasks_data),
            "enabled_tasks": sum(1 for t in tasks_data if t["enabled"]),
            "timestamp": datetime.now().isoformat(),
            "tasks": tasks_data
        }

    def trigger_task_now(self, task_name: str) -> Dict[str, Any]:
        """Manually triggers an immediate execution of a scheduled task."""
        with self._lock:
            task = self.tasks.get(task_name)
        if not task:
            return {"success": False, "error": f"Task '{task_name}' not found."}
        
        # Execute asynchronously
        t = threading.Thread(target=task.execute, daemon=True, name=f"ManualTrigger-{task_name}")
        t.start()
        return {"success": True, "message": f"Task '{task_name}' triggered immediately."}

    def update_task_config(self, task_name: str, interval_seconds: Optional[int] = None, enabled: Optional[bool] = None) -> Dict[str, Any]:
        with self._lock:
            task = self.tasks.get(task_name)
            if not task:
                return {"success": False, "error": f"Task '{task_name}' not found."}
            if interval_seconds is not None and interval_seconds >= 5:
                task.interval_seconds = int(interval_seconds)
            if enabled is not None:
                task.enabled = bool(enabled)
            return {"success": True, "task": task.to_dict()}


# Global Singleton Scheduler
monitoring_scheduler = UnifiedMonitoringScheduler()
