from deepagents_workshop.cli import main


if __name__ == "__main__":
    main(
        [
            "stream-release",
            "--repo",
            "langchain-ai/deepagents",
            "--package",
            "deepagents",
            "--topic",
            "Deep Agents Python SDK",
        ]
    )
