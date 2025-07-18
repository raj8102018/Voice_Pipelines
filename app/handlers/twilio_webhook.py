""" This module contains the functionality that handles incoming Twilio events (speech audio, DTMF, call status).
    Converts audio to text, routes it through the LLM, and generates a response. """