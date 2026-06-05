"""Shared singletons so all blueprints use the same engine + agent."""
from app.services.orb_engine import OrbEngine
from app.services.agent import OrbAgent

engine = OrbEngine()
agent = OrbAgent()
