"""Three nested spans, no model and no network needed."""

import time

import agentbi


@agentbi.tool(name="lookup")
def lookup(customer: str) -> str:
    time.sleep(0.05)
    return f"{customer}: 2 accounts"


@agentbi.agent(name="SupportAgent")
def answer(question: str) -> str:
    return lookup("CUST-0001")


@agentbi.workflow(name="SupportWorkflow")
def run(question: str) -> str:
    return answer(question)


if __name__ == "__main__":
    agentbi.init(project_name="quickstart", register=False)
    try:
        print(run("How many accounts do I have?"))
    finally:
        agentbi.shutdown()
