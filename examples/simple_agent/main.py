"""Simple agent example on the canonical AgentBI runtime."""

import agentbi

from openai import OpenAI

client = OpenAI(api_key="sk-dummy", base_url="http://localhost:11434/v1")


@agentbi.workflow(name="ResearchWorkflow")
def conduct_research(topic):
    print(f"Researching: {topic}")
    return _draft_research(topic)


@agentbi.agent(name="ResearchAgent", role="writer")
def _draft_research(topic):
    res1 = client.chat.completions.create(
        model="qwen3.5:4b",
        messages=[{"role": "user", "content": f"Create an outline for: {topic}"}]
    )
    print("Outline generated.")

    res2 = client.chat.completions.create(
        model="qwen3.5:4b",
        messages=[{"role": "user", "content": f"Write a paragraph about {topic} based on this outline: {res1.choices[0].message.content}"}]
    )
    print("Draft generated.")

    return res2.choices[0].message.content


if __name__ == "__main__":
    agentbi.init(project_name="simple-agent-example", register=False, auto_instrument=True)
    try:
        print(conduct_research("Quantum Computing"))
    finally:
        agentbi.shutdown()
