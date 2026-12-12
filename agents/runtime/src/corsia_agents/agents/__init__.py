"""Domain agents and their registry. Agents read only through the ToolGateway and only draft actions."""

from __future__ import annotations

from corsia_agents.agents._base import Agent, bundle_version
from corsia_agents.agents.copilot import Copilot
from corsia_agents.agents.results_reader import ResultsReader
from corsia_agents.agents.sepsis_sentinel import SepsisSentinel

AGENTS: dict[str, Agent] = {agent.name: agent for agent in (SepsisSentinel(), ResultsReader(), Copilot())}

__all__ = ["AGENTS", "Agent", "Copilot", "ResultsReader", "SepsisSentinel", "bundle_version"]
