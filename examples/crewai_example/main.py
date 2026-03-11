"""CrewAI example on the canonical AgentBI runtime."""

import agentbi
from agent_bi.telemetry.hooks.crewai import patch_crewai

from crewai import Agent, Task, Crew, Process

# Define dummy agent
researcher = Agent(
    role='Researcher',
    goal='Research topics',
    backstory='You are an expert researcher.',
    verbose=True,
    allow_delegation=False
)

# Define dummy task
task1 = Task(
    description='Analyze the given text.',
    expected_output='A summary.',
    agent=researcher
)

# Define crew
crew = Crew(
    agents=[researcher],
    tasks=[task1],
    process=Process.sequential
)

if __name__ == "__main__":
    agentbi.init(project_name="crewai-example", register=False, auto_instrument=True)
    patch_crewai()
    print("Starting Crew...")
    try:
        result = crew.kickoff()
        print(f"Result: {result}")
    except Exception as e:
        print(f"Crew failed/mocked: {e}")
    finally:
        agentbi.shutdown()
