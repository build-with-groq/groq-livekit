from dotenv import load_dotenv

from livekit import agents
from livekit.agents import AgentSession, Agent, RoomInputOptions
from livekit.plugins import (
    elevenlabs,
    groq,
    noise_cancellation,
    silero,
)
from livekit.plugins.turn_detector.multilingual import MultilingualModel

load_dotenv()



import aiohttp
from livekit.agents import worker

# Patch the broken method to avoid using 'proxy=' at session construction
_orig_run = worker.Worker.run
async def _patched_run(self):
    self._http_session = aiohttp.ClientSession()  # 🚫 no proxy
    return await _orig_run(self)
worker.Worker.run = _patched_run


class Assistant(Agent):
    def __init__(self) -> None:
        # System prompt is set here via instructions parameter
        super().__init__(
            instructions="""You are a helpful voice AI assistant powered by Groq with web search capabilities. 
You are conversational, friendly, and concise in your responses.
Keep your answers brief and natural for voice interaction. Respond in brief sentences and DO NOT use markdown.
When you need current information or factual data, use your web search capabilities to find accurate, up-to-date information.
If you don't know something and cannot search for it, admit it rather than making up information."""
        )


async def entrypoint(ctx: agents.JobContext):
    session = AgentSession(
        stt=groq.STT(model="whisper-large-v3-turbo", language="en"),
        llm=groq.LLM(model="groq/compound-mini"),
        tts=elevenlabs.TTS(model="eleven_flash_v2_5", voice_id="Xb7hH8MSUJpSbSDYk0k2"),
        vad=silero.VAD.load(),
        turn_detection=MultilingualModel(),
    )

    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_input_options=RoomInputOptions(
            # LiveKit Cloud enhanced noise cancellation
            # - If self-hosting, omit this parameter
            # - For telephony applications, use `BVCTelephony` for best results
            noise_cancellation=noise_cancellation.BVC(), 
        ),
    )

    await ctx.connect()

    # Say a greeting without requiring a user message first
    await session.say("Hello! I'm your voice assistant. How can I help you today?")


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
