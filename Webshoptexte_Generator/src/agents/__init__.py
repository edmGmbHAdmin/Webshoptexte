"""
Agents Module
Contains all specialized agents for the Webshoptexte Generator system

Autor: Lead Developer Coordinator
Datum: 2025-07-28
Version: 1.0.0
"""

# Import all agent classes for easy access
from .keyword_researcher import KeywordResearcherAgent
from .excel_analyzer import ExcelAnalyzerAgent

# Define what's available when importing from this module
__all__ = [
    'KeywordResearcherAgent',
    'ExcelAnalyzerAgent',
    # Future agents will be added here:
    # 'WebScraperAgent',
    # 'DataAnalyzerAgent',
    # 'TextWriterAgent',
    # 'TextReviewerAgent',
    # 'ExcelWriterAgent'
]

# Agent registry for dynamic loading
AGENT_REGISTRY = {
    'KeywordResearcherAgent': KeywordResearcherAgent,
    'ExcelAnalyzerAgent': ExcelAnalyzerAgent,
    # Add other agents as they are implemented
}

def get_agent_class(agent_class_name: str):
    """
    Get an agent class by name from the registry
    
    Args:
        agent_class_name: Name of the agent class
        
    Returns:
        Agent class or None if not found
    """
    return AGENT_REGISTRY.get(agent_class_name)