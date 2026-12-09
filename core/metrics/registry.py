"""Discovers every metric file and serves lookups. Nothing is registered by hand.

A metric file is any module inside a group folder (core/metrics/<group>/*.py) that defines a
module-level ``SPEC``. Modules without a SPEC (empty placeholders) are skipped, and listed by
``find_unregistered_modules`` so a forgotten SPEC does not go unnoticed.
"""

from __future__ import annotations

import importlib
import pkgutil
from functools import lru_cache
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from core.metrics.base import GROUPS, MetricSpec

METRICS_PACKAGE = "core.metrics"


def _scan(package_name: str) -> tuple[dict[str, MetricSpec], list[str]]:
    package = importlib.import_module(package_name)
    for folder in package.__path__:
        for child in sorted(Path(folder).iterdir()):
            if child.is_dir() and child.name in GROUPS and not (child / "__init__.py").exists():
                # Without __init__.py Python would skip the whole folder and its metrics silently.
                raise ValueError(f"Metric group folder {child} is missing its __init__.py.")
    specs: dict[str, MetricSpec] = {}
    sources: dict[str, str] = {}
    skipped: list[str] = []

    for group_info in sorted(pkgutil.iter_modules(package.__path__), key=lambda m: m.name):
        if not group_info.ispkg:
            continue  # base.py, helpers.py, registry.py are not metric groups
        group_name = group_info.name
        group_pkg = importlib.import_module(f"{package_name}.{group_name}")
        for mod_info in sorted(pkgutil.iter_modules(group_pkg.__path__), key=lambda m: m.name):
            if mod_info.ispkg:
                continue
            module_name = f"{package_name}.{group_name}.{mod_info.name}"
            module = importlib.import_module(module_name)
            spec = getattr(module, "SPEC", None)
            if spec is None:
                skipped.append(module_name)
                continue
            if not isinstance(spec, MetricSpec):
                raise TypeError(f"{module_name}.SPEC must be a MetricSpec, got {type(spec).__name__}.")
            if spec.group != group_name:
                raise ValueError(
                    f"{module_name}: SPEC.group is {spec.group!r} but the file lives in folder {group_name!r}."
                )
            if spec.id in specs:
                raise ValueError(f"Duplicate metric id {spec.id!r} in {module_name} and {sources[spec.id]}.")
            specs[spec.id] = spec
            sources[spec.id] = module_name
    return specs, skipped


def discover_metrics(package_name: str = METRICS_PACKAGE) -> dict[str, MetricSpec]:
    """Scan a metrics package and return {metric_id: MetricSpec}. Raises on any invalid metric file."""
    return _scan(package_name)[0]


def find_unregistered_modules(package_name: str = METRICS_PACKAGE) -> list[str]:
    """Metric-folder modules that define no SPEC (placeholders, or a forgotten SPEC)."""
    return _scan(package_name)[1]


@lru_cache(maxsize=1)
def get_registry() -> Mapping[str, MetricSpec]:
    """Read-only {metric_id: MetricSpec} for the real project tree, discovered once."""
    return MappingProxyType(discover_metrics())


def clear_registry_cache() -> None:
    get_registry.cache_clear()


def get_metric(metric_id: str) -> MetricSpec:
    registry = get_registry()
    try:
        return registry[metric_id]
    except (KeyError, TypeError):
        raise ValueError(f"Unknown metric {metric_id!r}. Available: {sorted(registry)}") from None


def list_metrics(group: str | None = None) -> list[MetricSpec]:
    """All metrics (optionally one group), sorted by group then name."""
    specs = [s for s in get_registry().values() if group is None or s.group == group]
    return sorted(specs, key=lambda s: (s.group, s.name))
