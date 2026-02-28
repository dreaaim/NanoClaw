from setuptools import setup, find_packages

setup(
    name="nanoclaw",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "agent-framework",  # Microsoft Agent Framework
        "agent-framework-ag-ui",  # Agent Framework AG-UI integration
        "openai",  # OpenAI SDK
        "mem0ai",  # Memory management
        "chromadb",  # Vector store for memory
        "fastapi",  # FastAPI for AG-UI server
        "uvicorn",  # Uvicorn for AG-UI server
        "azure-identity",  # Azure identity for authentication
    ],
    author="Your Name",
    author_email="your.email@example.com",
    description="A Python project for [project description]",
    long_description=open("README.md", encoding="utf-8").read(),
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/nanoclaw",
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.6",
)