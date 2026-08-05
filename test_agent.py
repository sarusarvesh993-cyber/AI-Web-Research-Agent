from agent import run_research_agent

question = "Research Pinecone vector database pricing and summarize it with sources"

for event in run_research_agent(question, max_tool_calls=3):
    print("\n" + "=" * 80)

    if event["type"] == "activity":
        print(event["content"])

    elif event["type"] == "final":
        print("FINAL REPORT")
        print("=" * 80)
        print(event["content"])