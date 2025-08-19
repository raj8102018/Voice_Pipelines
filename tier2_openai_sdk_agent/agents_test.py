"""This module contains an example of using the Agents library"""
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from shared.config import config
from agents import GuardrailFunctionOutput,InputGuardrail,InputGuardrailTripwireTriggered,Agent, Runner
from openai.types.responses import ResponseTextDeltaEvent

from pydantic import BaseModel
class question_output(BaseModel):
    is_related: bool
    reasoning: str

guardrail_agent = Agent(
    name="Guardrail Agent",
    instructions="Check if the user is asking about engineering.",
    output_type=question_output
)

async def question_guardrail(ctx, agent, input_data):
    result = await Runner.run(guardrail_agent, input_data, context=ctx.context)
    final_output = result.final_output_as(question_output)
    return GuardrailFunctionOutput(
        output_info=final_output,
        tripwire_triggered=not final_output.is_related,
    )

geotech_agent = Agent(
   name="geotechnical engineer",
   handoff_description="specialist agent for geotechnical engineering",
   instructions="You are a geotechnical engineer. You can answer questions about soil mechanics"
)

environ_agent = Agent(
   name="Environmental engineer",
   handoff_description="specialist agent for environmental engineering",
   instructions="You are a environmental engineer. You can answer questions about soil contamination, waste management, and environmental impact assessments."
)

triage_agent = Agent(
    name="Triage Agent",
    instructions="You determine which agent to use based on the user's question",
    handoffs=[geotech_agent,environ_agent],
    input_guardrails=[InputGuardrail(guardrail_function=question_guardrail)],
)
async def main():
    try:
        result = Runner.run_streamed(triage_agent, "the captain of indian cricket team in 2015. return only answer?")
        async for event in result.stream_events():
         if event.type == "raw_response_event" and isinstance(event.data, ResponseTextDeltaEvent):
               print(event.data.delta, end="", flush=True)
         print(result.final_output)
    except Exception as e:
        print(f"Guardrail blocked this input: {e}")

    result = await Runner.run(triage_agent, "who is karl terzaghi?")
    print(result.final_output)
    
if __name__ == "__main__":
    import asyncio
    asyncio.run(main())