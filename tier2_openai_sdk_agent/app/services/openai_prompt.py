"""This module contains the functionality that formats user input into a prompt for the OpenAI API."""
import os
import sys
import openai
from typing import List, Dict, Optional

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
from shared.config import config

openai.api_key = config.OPENAI_API_KEY

DEFAULT_SYSTEM_PROMPT = "You are a helpful voice assistant."

def run_agent_conversation(
    user_input: str,
    conversation_history: Optional[List[Dict[str, str]]] = None,
    agent_instructions: Optional[str] = None,
    model: str = "gpt-3.5-turbo",
    temperature: float = 0.7
) -> str:
    """
    Handles a single turn of conversation with the OpenAI agent.
    :param user_input: The latest user message (string).
    :param conversation_history: List of previous messages (optional, for context).
    :param agent_instructions: System prompt or agent instructions (optional).
    :param model: OpenAI model to use.
    :param temperature: Sampling temperature.
    :return: The agent's response (string).
    """
    if conversation_history is None:
        conversation_history = []
    if agent_instructions is None:
        agent_instructions = DEFAULT_SYSTEM_PROMPT

    messages = [{"role": "system", "content": agent_instructions}]
    messages += conversation_history
    messages.append({"role": "user", "content": user_input})

    response = openai.ChatCompletion.create(
        model=model,
        messages=messages,
        temperature=temperature,
    )
    agent_reply = response.choices[0].message['content']
    return agent_reply